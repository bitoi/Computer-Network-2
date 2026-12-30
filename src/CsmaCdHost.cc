#include "CsmaCdHost.h"
#include "SharedChannel.h"
#include "MacFrame_m.h"
#include <algorithm>
#include <cstdio>

namespace csmacd_aloha {

Define_Module(CsmaCdHost);

long CsmaCdHost::globalTxCounter = 0;

CsmaCdHost::~CsmaCdHost()
{
    cancelAndDelete(txTriggerEvent);
    cancelAndDelete(endTxEvent);
    cancelAndDelete(endJamEvent);
    cancelAndDelete(backoffEvent);
    cancelAndDelete(ifgEndEvent);
}

void CsmaCdHost::initialize()
{
    numHosts = par("numHosts");
    frameDuration = par("frameDuration");
    jamDuration = par("jamDuration");
    propDelay = par("propDelay");
    ifgDuration = par("ifgDuration");
    slotTime = par("slotTime");
    targetG = par("targetG");
    useBackoff = par("useBackoff");
    maxRetries = par("maxRetries");
    maxBackoffExp = par("maxBackoffExp");
    queueCapacity = par("queueCapacity");

    if (targetG <= 0) {
        throw cRuntimeError("targetG must be positive (got %g)", targetG);
    }

    meanIA = (numHosts * frameDuration.dbl()) / targetG;
    state = IDLE;
    activeRxCount = 0;
    idleSince = simTime() - ifgDuration; // medium is idle long enough at start-up
    currentTxId = -1;
    retryCount = 0;
    txQueue.clear();
    queueLen = 0;
    collisionsDetected = 0;
    retransmissions = 0;
    droppedFrames = 0;
    queueDrops = 0;

    txTriggerEvent = new cMessage("txTrigger");
    endTxEvent = new cMessage("endTx");
    endJamEvent = new cMessage("endJam");
    backoffEvent = new cMessage("backoff");
    ifgEndEvent = new cMessage("ifgEnd");
    bus = dynamic_cast<SharedChannel *>(getParentModule()->getSubmodule("bus"));

    WATCH(activeRxCount);
    WATCH(retryCount);
    WATCH(queueLen);
    WATCH_LIST(txQueue);
    WATCH(collisionsDetected);
    WATCH(retransmissions);
    WATCH(droppedFrames);
    WATCH(queueDrops);

    scheduleAt(simTime() + exponential(meanIA, ARRIVAL_RNG), txTriggerEvent);
}

void CsmaCdHost::beginServingFrame(simtime_t genTime)
{
    retryCount = 0;
    frameGenTime = genTime;
    tryTransmit();
}

void CsmaCdHost::tryTransmit()
{
    // 1-persistent carrier sense. As in IEEE 802.3, EVERY station (not only the last sender)
    // lets the medium stay idle for one IFG before it transmits.
    if (activeRxCount > 0) {
        state = WAITING_IDLE;
        if (bus) {
            bus->recordTrace(getIndex(), "WAIT_START", currentTxId);
        }
    }
    else if (simTime() >= idleSince + ifgDuration) {
        startTransmission();
    }
    else {
        state = IFG;
        scheduleAt(idleSince + ifgDuration, ifgEndEvent);
        if (bus) {
            bus->recordTrace(getIndex(), "IFG_START", currentTxId, (idleSince + ifgDuration - simTime()).dbl() * 1000.0);
        }
    }
}

void CsmaCdHost::finishCurrentFrame()
{
    retryCount = 0;
    currentTxId = -1;
    if (!txQueue.empty()) {
        simtime_t nextGen = txQueue.front();
        txQueue.pop_front();
        queueLen = static_cast<int>(txQueue.size());
        beginServingFrame(nextGen);
    }
    else {
        state = IDLE;
    }
}

void CsmaCdHost::startTransmission()
{
    currentTxId = ++globalTxCounter;
    state = TRANSMITTING;

    MacFrame *frame = new MacFrame("DATA_START");
    frame->setSignalType(DATA_START);
    frame->setSrcId(getIndex());
    frame->setTxId(currentTxId);
    frame->setFrameDuration(frameDuration);
    send(frame, "port$o");

    if (bus) {
        bus->recordTrace(getIndex(), "TX_START", currentTxId);
    }

    if (activeRxCount > 0) {
        // Another signal arrived during the last third of the IFG: collision from the first bit
        abortWithJam();
    }
    else {
        scheduleAt(simTime() + frameDuration, endTxEvent);
    }
}

void CsmaCdHost::abortWithJam()
{
    // Collision Detection: abort frame immediately and emit Jam signal
    cancelEvent(endTxEvent);
    state = JAMMING;
    collisionsDetected++;

    if (bus) {
        bus->recordTrace(getIndex(), "CD_JAM", currentTxId, jamDuration.dbl() * 1000.0);
    }

    MacFrame *jam = new MacFrame("JAM_START");
    jam->setSignalType(JAM_START);
    jam->setSrcId(getIndex());
    jam->setTxId(currentTxId);
    jam->setFrameDuration(jamDuration);
    send(jam, "port$o");

    scheduleAt(simTime() + jamDuration, endJamEvent);
    if (hasGUI()) {
        bubble("Collision! Sending JAM");
    }
}

void CsmaCdHost::handleMessage(cMessage *msg)
{
    if (msg == txTriggerEvent) {
        scheduleAt(simTime() + exponential(meanIA, ARRIVAL_RNG), txTriggerEvent);
        simtime_t now = simTime();
        if (bus) {
            bus->recordFrameGenerated(now);
        }

        if (state == IDLE) {
            if (bus) {
                bus->recordTrace(getIndex(), "GEN");
            }
            beginServingFrame(now);
        }
        else if (static_cast<int>(txQueue.size()) < queueCapacity) {
            txQueue.push_back(now);
            queueLen = static_cast<int>(txQueue.size());
            if (bus) {
                bus->recordTrace(getIndex(), "ENQUEUE", -1, static_cast<double>(txQueue.size()));
            }
        }
        else {
            queueDrops++;
            if (bus) {
                bus->recordQueueOverflowDrop(now);
                bus->recordTrace(getIndex(), "QUEUE_DROP", -1, static_cast<double>(txQueue.size()));
            }
            if (hasGUI()) {
                bubble("Queue FULL! Dropped");
            }
        }
    }
    else if (msg == endTxEvent) {
        MacFrame *frame = new MacFrame("DATA_END");
        frame->setSignalType(DATA_END);
        frame->setSrcId(getIndex());
        frame->setTxId(currentTxId);
        frame->setFrameDuration(frameDuration);
        send(frame, "port$o");

        if (bus) {
            bus->recordFrameSuccessDelay(frameGenTime, (simTime() - frameGenTime).dbl());
        }

        idleSince = simTime();
        finishCurrentFrame();
    }
    else if (msg == ifgEndEvent) {
        startTransmission();
    }
    else if (msg == endJamEvent) {
        idleSince = simTime();
        MacFrame *frame = new MacFrame("JAM_END");
        frame->setSignalType(JAM_END);
        frame->setSrcId(getIndex());
        frame->setTxId(currentTxId);
        frame->setFrameDuration(jamDuration);
        send(frame, "port$o");

        currentTxId = -1;

        if (!useBackoff) {
            finishCurrentFrame();
        }
        else {
            // IEEE 802.3 Truncated Binary Exponential Backoff
            retryCount++;
            if (retryCount >= maxRetries) {
                droppedFrames++;
                if (bus) {
                    bus->recordMaxRetryDrop(frameGenTime);
                    bus->recordTrace(getIndex(), "DROP", currentTxId, retryCount);
                }
                if (hasGUI()) {
                    bubble("16 collisions! Frame dropped");
                }
                finishCurrentFrame();
            }
            else {
                retransmissions++;
                if (bus) {
                    bus->recordFrameRetransmission();
                }
                int expVal = std::min(retryCount, maxBackoffExp);
                int k = intrand(1 << expVal);
                state = BACKOFF;
                if (bus) {
                    bus->recordTrace(getIndex(), "BACKOFF", currentTxId, k * slotTime.dbl() * 1000.0);
                }
                scheduleAt(simTime() + k * slotTime, backoffEvent);
            }
        }
    }
    else if (msg == backoffEvent) {
        // CSMA/CD performs carrier sense before retransmitting
        if (bus) {
            bus->recordTrace(getIndex(), "RETRY", currentTxId);
        }
        tryTransmit();
    }
    else {
        MacFrame *frame = check_and_cast<MacFrame *>(msg);
        int sig = frame->getSignalType();

        if (sig == DATA_START) {
            activeRxCount++;
            if (state == TRANSMITTING) {
                abortWithJam();
            }
            else if (state == IFG && simTime() < ifgEndEvent->getArrivalTime() - ifgDuration / 3) {
                // IEEE 802.3 interFrameSpacingPart1: carrier restarts the IFG.
                // In the last third (Part2) carrier is ignored and the station transmits anyway.
                cancelEvent(ifgEndEvent);
                state = WAITING_IDLE;
                if (bus) {
                    bus->recordTrace(getIndex(), "WAIT_START", currentTxId);
                }
            }
        }
        else if (sig == DATA_END || sig == JAM_END) {
            activeRxCount--;
            ASSERT(activeRxCount >= 0);
            if (activeRxCount == 0) {
                // While an IFG is already running (Part2) its end time was fixed by the earlier idle start
                idleSince = simTime();
                if (state == WAITING_IDLE) {
                    // 1-persistent: transmit one IFG after the channel becomes idle
                    tryTransmit();
                }
            }
        }
        else {
            throw cRuntimeError("CsmaCdHost received unexpected signalType %d", sig);
        }

        delete frame;
    }
}

void CsmaCdHost::finish()
{
    recordScalar("collisionsDetected", collisionsDetected);
    recordScalar("retransmissions", retransmissions);
    recordScalar("droppedFrames", droppedFrames);
    recordScalar("queueDrops", queueDrops);
}

void CsmaCdHost::refreshDisplay() const
{
    const char *stateLabel = "IDLE";
    const char *iconColor = "";
    const char *textColor = "#555555";
    switch (state) {
        case IDLE:
            stateLabel = "IDLE";
            iconColor = "";
            textColor = "#555555";
            break;
        case WAITING_IDLE:
            stateLabel = "WAIT";
            iconColor = "blue";
            textColor = "#0055aa";
            break;
        case TRANSMITTING:
            stateLabel = "TX";
            iconColor = "yellow";
            textColor = "#808000";
            break;
        case JAMMING:
            stateLabel = "JAM!";
            iconColor = "red";
            textColor = "#aa0000";
            break;
        case BACKOFF:
            stateLabel = "BACKOFF";
            iconColor = "orange";
            textColor = "#b35900";
            break;
        case IFG:
            stateLabel = "IFG";
            iconColor = "#27ae60";
            textColor = "#1e8449";
            break;
    }

    int len = static_cast<int>(txQueue.size());
    bool queueFull = (len >= queueCapacity);
    char label[64];
    if (queueFull) {
        std::snprintf(label, sizeof(label), "%s\nq=%d/%d FULL", stateLabel, len, queueCapacity);
    }
    else {
        std::snprintf(label, sizeof(label), "%s\nq=%d/%d", stateLabel, len, queueCapacity);
    }

    cDisplayString &ds = getDisplayString();
    ds.setTagArg("i", 1, iconColor);
    ds.setTagArg("i2", 0, queueFull ? "status/excl" : "");
    ds.setTagArg("t", 0, label);
    ds.setTagArg("t", 1, "t");
    ds.setTagArg("t", 2, queueFull ? "#8e44ad" : textColor);
}

} // namespace csmacd_aloha
