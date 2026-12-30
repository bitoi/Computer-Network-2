#include "AlohaHost.h"
#include "SharedChannel.h"
#include "MacFrame_m.h"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>

namespace csmacd_aloha {

Define_Module(AlohaHost);

long AlohaHost::globalTxCounter = 0;

AlohaHost::~AlohaHost()
{
    cancelAndDelete(txTriggerEvent);
    cancelAndDelete(slotTxEvent);
    cancelAndDelete(endTxEvent);
    cancelAndDelete(ackTimeoutEvent);
    cancelAndDelete(backoffEvent);
}

void AlohaHost::initialize()
{
    numHosts = par("numHosts");
    frameDuration = par("frameDuration");
    slotDuration = par("slotDuration");
    isSlotted = (slotDuration > SIMTIME_ZERO);
    targetG = par("targetG");
    useBackoff = par("useBackoff");
    ackTimeout = par("ackTimeout");
    maxRetries = par("maxRetries");
    maxBackoffExp = par("maxBackoffExp");
    queueCapacity = par("queueCapacity");

    if (targetG <= 0) {
        throw cRuntimeError("targetG must be positive (got %g)", targetG);
    }

    meanIA = (numHosts * frameDuration.dbl()) / targetG;
    state = IDLE;
    currentTxId = -1;
    retryCount = 0;
    txQueue.clear();
    queueLen = 0;
    retransmissions = 0;
    droppedFrames = 0;
    queueDrops = 0;

    txTriggerEvent = new cMessage("txTrigger");
    slotTxEvent = new cMessage("slotTx");
    endTxEvent = new cMessage("endTx");
    ackTimeoutEvent = new cMessage("ackTimeout");
    backoffEvent = new cMessage("backoff");
    bus = dynamic_cast<SharedChannel *>(getParentModule()->getSubmodule("bus"));

    WATCH(isSlotted);
    WATCH(retryCount);
    WATCH(queueLen);
    WATCH_LIST(txQueue);
    WATCH(retransmissions);
    WATCH(droppedFrames);
    WATCH(queueDrops);

    scheduleAt(simTime() + exponential(meanIA, ARRIVAL_RNG), txTriggerEvent);
}

simtime_t AlohaHost::nextSlotBoundary(simtime_t t) const
{
    int64_t slotIdx = static_cast<int64_t>(std::floor((t / slotDuration) + 1e-12)) + 1;
    return slotIdx * slotDuration;
}

void AlohaHost::beginServingFrame(simtime_t genTime)
{
    retryCount = 0;
    frameGenTime = genTime;
    if (!isSlotted) {
        startTransmission();
    }
    else {
        state = WAITING_SLOT;
        if (bus) {
            bus->recordTrace(getIndex(), "WAIT_SLOT");
        }
        scheduleAt(nextSlotBoundary(simTime()), slotTxEvent);
    }
}

void AlohaHost::finishCurrentFrame()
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

void AlohaHost::startTransmission()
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

void AlohaHost::handleMessage(cMessage *msg)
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
    else if (msg == slotTxEvent) {
        startTransmission();
    }
    else if (msg == endTxEvent) {
        lastTxEndTime = simTime();
        MacFrame *frame = new MacFrame("DATA_END");
        frame->setSignalType(DATA_END);
        frame->setSrcId(getIndex());
        frame->setTxId(currentTxId);
        frame->setFrameDuration(frameDuration);
        send(frame, "port$o");

        if (!useBackoff) {
            finishCurrentFrame();
        }
        else {
            state = WAIT_ACK;
            if (bus) {
                bus->recordTrace(getIndex(), "WAIT_ACK", currentTxId, ackTimeout.dbl() * 1000.0);
            }
            scheduleAt(simTime() + ackTimeout, ackTimeoutEvent);
        }
    }
    else if (msg == ackTimeoutEvent) {
        // Both Pure and Slotted ALOHA detect collision only when ACK does not arrive before timeout
        retryCount++;
        if (retryCount > maxRetries) {
            droppedFrames++;
            if (bus) {
                bus->recordMaxRetryDrop(frameGenTime);
                bus->recordTrace(getIndex(), "DROP", currentTxId, retryCount);
            }
            if (hasGUI()) {
                bubble("Max retries! Frame dropped");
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

            if (!isSlotted) {
                simtime_t backoffDur = k * frameDuration;
                if (bus) {
                    bus->recordTrace(getIndex(), "BACKOFF", currentTxId, backoffDur.dbl() * 1000.0);
                }
                scheduleAt(simTime() + backoffDur, backoffEvent);
            }
            else {
                int64_t curSlot = static_cast<int64_t>(std::floor((simTime() / slotDuration) + 1e-12));
                simtime_t targetTime = (curSlot + 1 + k) * slotDuration;
                if (bus) {
                    bus->recordTrace(getIndex(), "BACKOFF", currentTxId, (targetTime - simTime()).dbl() * 1000.0);
                }
                scheduleAt(targetTime, backoffEvent);
            }

            if (hasGUI()) {
                bubble("No ACK! Backoff");
            }
        }
    }
    else if (msg == backoffEvent) {
        // ALOHA retransmits without carrier sensing (Slotted ALOHA is aligned to a slot boundary)
        if (bus) {
            bus->recordTrace(getIndex(), "RETRY", currentTxId);
        }
        startTransmission();
    }
    else {
        MacFrame *frame = check_and_cast<MacFrame *>(msg);
        if (frame->getSignalType() == ACK && state == WAIT_ACK && frame->getTxId() == currentTxId) {
            cancelEvent(ackTimeoutEvent);
            if (bus) {
                // Delay ends when the successful transmission ends (same definition as CSMA/CD), not when the ACK arrives
                bus->recordFrameSuccessDelay(frameGenTime, (lastTxEndTime - frameGenTime).dbl());
                bus->recordTrace(getIndex(), "ACK_RX", currentTxId);
            }
            if (hasGUI()) {
                bubble("ACK received");
            }
            finishCurrentFrame();
        }
        delete frame;
    }
}

void AlohaHost::finish()
{
    recordScalar("retransmissions", retransmissions);
    recordScalar("droppedFrames", droppedFrames);
    recordScalar("queueDrops", queueDrops);
}

void AlohaHost::refreshDisplay() const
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
        case WAITING_SLOT:
            stateLabel = "WAIT_SLOT";
            iconColor = "#8e44ad";
            textColor = "#8e44ad";
            break;
        case TRANSMITTING:
            stateLabel = "TX";
            iconColor = "yellow";
            textColor = "#808000";
            break;
        case WAIT_ACK:
            stateLabel = "WAIT_ACK";
            iconColor = "cyan";
            textColor = "#008080";
            break;
        case BACKOFF:
            stateLabel = "BACKOFF";
            iconColor = "orange";
            textColor = "#b35900";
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
