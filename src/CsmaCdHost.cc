#include "CsmaCdHost.h"
#include "SharedChannel.h"
#include "MacFrame_m.h"
#include <algorithm>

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
    currentTxId = -1;
    retryCount = 0;
    txQueue.clear();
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
    WATCH(collisionsDetected);
    WATCH(retransmissions);
    WATCH(droppedFrames);
    WATCH(queueDrops);

    scheduleAt(simTime() + exponential(meanIA), txTriggerEvent);
}

void CsmaCdHost::beginServingFrame(simtime_t genTime)
{
    retryCount = 0;
    frameGenTime = genTime;
    if (activeRxCount == 0) {
        startTransmission();
    }
    else {
        // 1-persistent Carrier Sense: wait until channel becomes idle
        state = WAITING_IDLE;
        if (bus) {
            bus->recordTrace(getIndex(), "WAIT_START");
        }
    }
}

void CsmaCdHost::finishCurrentFrame(bool applyIfg)
{
    retryCount = 0;
    currentTxId = -1;
    if (applyIfg && ifgDuration > SIMTIME_ZERO) {
        state = IFG;
        scheduleAt(simTime() + ifgDuration, ifgEndEvent);
    }
    else if (!txQueue.empty()) {
        simtime_t nextGen = txQueue.front();
        txQueue.pop_front();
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

    scheduleAt(simTime() + frameDuration, endTxEvent);
}

void CsmaCdHost::handleMessage(cMessage *msg)
{
    if (msg == txTriggerEvent) {
        scheduleAt(simTime() + exponential(meanIA), txTriggerEvent);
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

        finishCurrentFrame(true);
    }
    else if (msg == ifgEndEvent) {
        if (!txQueue.empty()) {
            simtime_t nextGen = txQueue.front();
            txQueue.pop_front();
            beginServingFrame(nextGen);
        }
        else {
            state = IDLE;
        }
    }
    else if (msg == endJamEvent) {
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
                finishCurrentFrame(false);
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
        if (activeRxCount == 0) {
            if (bus) {
                bus->recordTrace(getIndex(), "RETRY", currentTxId);
            }
            startTransmission();
        }
        else {
            state = WAITING_IDLE;
            if (bus) {
                bus->recordTrace(getIndex(), "WAIT_START", currentTxId);
            }
        }
    }
    else {
        MacFrame *frame = check_and_cast<MacFrame *>(msg);
        int sig = frame->getSignalType();

        if (sig == DATA_START) {
            activeRxCount++;
            if (state == TRANSMITTING) {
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
        }
        else if (sig == DATA_END || sig == JAM_END) {
            activeRxCount--;
            ASSERT(activeRxCount >= 0);
            if (activeRxCount == 0 && state == WAITING_IDLE) {
                // 1-persistent: transmit immediately once channel becomes idle
                startTransmission();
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
    switch (state) {
        case IDLE:
            getDisplayString().setTagArg("i", 1, "");
            getDisplayString().setTagArg("t", 0, "");
            break;
        case WAITING_IDLE:
            getDisplayString().setTagArg("i", 1, "blue");
            getDisplayString().setTagArg("t", 0, "WAIT");
            getDisplayString().setTagArg("t", 2, "#0055aa");
            break;
        case TRANSMITTING:
            getDisplayString().setTagArg("i", 1, "yellow");
            getDisplayString().setTagArg("t", 0, "TX");
            getDisplayString().setTagArg("t", 2, "#808000");
            break;
        case JAMMING:
            getDisplayString().setTagArg("i", 1, "red");
            getDisplayString().setTagArg("t", 0, "JAM!");
            getDisplayString().setTagArg("t", 2, "#aa0000");
            break;
        case BACKOFF:
            getDisplayString().setTagArg("i", 1, "orange");
            getDisplayString().setTagArg("t", 0, "BACKOFF");
            getDisplayString().setTagArg("t", 2, "#b35900");
            break;
        case IFG:
            getDisplayString().setTagArg("i", 1, "#27ae60");
            getDisplayString().setTagArg("t", 0, "IFG");
            getDisplayString().setTagArg("t", 2, "#1e8449");
            break;
    }
}

} // namespace csmacd_aloha
