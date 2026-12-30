#include "SharedChannel.h"
#include "MacFrame_m.h"
#include <algorithm>
#include <iomanip>

namespace csmacd_aloha {

Define_Module(SharedChannel);

void SharedChannel::initialize()
{
    propDelay = par("propDelay");
    frameDuration = par("frameDuration");
    targetG = par("targetG");
    broadcastSignals = par("broadcastSignals");
    sendAck = par("sendAck");
    useLinearBus = par("useLinearBus");
    busLength = par("busLength");
    propagationSpeed = par("propagationSpeed");
    enableTrace = par("enableTrace");
    traceEndTime = par("traceEndTime");

    if (enableTrace) {
        std::string tfPath = par("traceFile").stdstringValue();
        if (!tfPath.empty()) {
            traceOut.open(tfPath);
            if (traceOut.is_open()) {
                traceOut << "time_ms,node_id,event,tx_id,extra_ms\n";
            }
        }
    }

    int n = gateSize("port");
    hostSuccess.assign(n, 0);
    if (useLinearBus) {
        if (propagationSpeed <= 0) {
            throw cRuntimeError("propagationSpeed must be positive (got %g)", propagationSpeed);
        }
        maxPropDelay = SimTime(busLength / propagationSpeed);
        posDelay.resize(n);
        for (int i = 0; i < n; ++i) {
            double x_i = (n > 1) ? (busLength * i / static_cast<double>(n - 1)) : 0.0;
            posDelay[i] = SimTime(x_i / propagationSpeed);
        }
        meanPropDelaySec = (n > 1)
            ? (static_cast<double>(n + 1) / (3.0 * (n - 1)) * maxPropDelay.dbl())
            : 0.0;
    }
    else {
        maxPropDelay = propDelay;
        meanPropDelaySec = propDelay.dbl();
    }

    channelStateSignal = registerSignal("channelState");
    currentChannelState = 0;
    emit(channelStateSignal, currentChannelState);

    WATCH(totalAttempts);
    WATCH(totalSuccess);
    WATCH(totalCollisions);
    WATCH(currentChannelState);
}

simtime_t SharedChannel::getPropDelay(int srcIdx, int dstIdx) const
{
    if (!useLinearBus) {
        return propDelay;
    }
    return (posDelay[srcIdx] >= posDelay[dstIdx])
        ? (posDelay[srcIdx] - posDelay[dstIdx])
        : (posDelay[dstIdx] - posDelay[srcIdx]);
}

simtime_t SharedChannel::getAckRttDelay(int nodeIdx) const
{
    if (!useLinearBus) {
        return propDelay;
    }
    simtime_t hubPos = maxPropDelay / 2;
    simtime_t oneWay = (posDelay[nodeIdx] >= hubPos)
        ? (posDelay[nodeIdx] - hubPos)
        : (hubPos - posDelay[nodeIdx]);
    return 2 * oneWay;
}

void SharedChannel::recordTrace(int nodeId, const char *eventName, long txId, double extraMs)
{
    if (!enableTrace || !traceOut.is_open() || simTime() > traceEndTime) {
        return;
    }
    traceOut << std::fixed << std::setprecision(6)
             << (simTime().dbl() * 1000.0) << ","
             << nodeId << ","
             << eventName << ","
             << txId << ","
             << extraMs << "\n";
}

void SharedChannel::recordFrameGenerated(simtime_t genTime)
{
    if (genTime >= getSimulation()->getWarmupPeriod()) {
        totalGeneratedFrames++;
    }
}

void SharedChannel::recordFrameRetransmission()
{
    if (simTime() >= getSimulation()->getWarmupPeriod()) {
        totalRetransmissions++;
    }
}

void SharedChannel::recordFrameSuccessDelay(simtime_t genTime, double delaySec)
{
    if (genTime >= getSimulation()->getWarmupPeriod()) {
        totalMeasuredSuccess++;
        sumSuccessDelaySec += delaySec;
    }
}

void SharedChannel::recordMaxRetryDrop(simtime_t genTime)
{
    if (genTime >= getSimulation()->getWarmupPeriod()) {
        totalMaxRetryDrops++;
    }
}

void SharedChannel::recordQueueOverflowDrop(simtime_t genTime)
{
    if (genTime >= getSimulation()->getWarmupPeriod()) {
        totalQueueDrops++;
    }
}

void SharedChannel::broadcastToOthers(cPacket *pkt, int senderIdx)
{
    MacFrame *mf = check_and_cast<MacFrame *>(pkt);
    short prio = (mf->getSignalType() == DATA_START) ? 0 : 1;
    int n = gateSize("port");
    for (int j = 0; j < n; ++j) {
        if (j != senderIdx) {
            cPacket *copy = pkt->dup();
            copy->setSchedulingPriority(prio);
            sendDelayed(copy, getPropDelay(senderIdx, j), "port$o", j);
        }
    }
}

void SharedChannel::updateChannelState()
{
    if (activeTxCounted.empty()) {
        currentChannelState = 0;
    }
    else if (activeTxCounted.size() == 1 && collidedTxIds.empty()) {
        currentChannelState = 1;
    }
    else {
        currentChannelState = 2;
    }
    emit(channelStateSignal, currentChannelState);
}

void SharedChannel::handleMessage(cMessage *msg)
{
    MacFrame *frame = check_and_cast<MacFrame *>(msg);
    int senderIdx = frame->getArrivalGate()->getIndex();
    long txId = frame->getTxId();
    int sig = frame->getSignalType();
    simtime_t warmup = getSimulation()->getWarmupPeriod();

    if (sig == DATA_START) {
        bool inMeasure = (simTime() >= warmup);
        if (inMeasure) {
            totalAttempts++;
        }

        if (!activeTxCounted.empty()) {
            for (const auto &kv : activeTxCounted) {
                collidedTxIds.insert(kv.first);
            }
            collidedTxIds.insert(txId);
        }

        activeTxCounted[txId] = inMeasure;
        updateChannelState();
        recordTrace(-1, (currentChannelState == 1) ? "CH_TX" : "CH_COLL", txId, senderIdx);

        if (broadcastSignals) {
            broadcastToOthers(frame, senderIdx);
        }
    }
    else if (sig == JAM_START) {
        collidedTxIds.insert(txId);
        currentChannelState = 2;
        emit(channelStateSignal, currentChannelState);
        // Do NOT broadcast JAM_START to keep strict 1-to-1 DATA_START <-> DATA_END/JAM_END balance.
    }
    else if (sig == DATA_END) {
        auto it = activeTxCounted.find(txId);
        bool counted = false;
        if (it != activeTxCounted.end()) {
            counted = it->second;
            activeTxCounted.erase(it);
        }

        bool collided = (collidedTxIds.erase(txId) > 0);
        if (!collided) {
            if (counted) {
                totalSuccess++;
                hostSuccess[senderIdx]++;
            }
            if (sendAck) {
                MacFrame *ack = new MacFrame("ACK");
                ack->setSignalType(ACK);
                ack->setSrcId(-1);
                ack->setTxId(txId);
                ack->setFrameDuration(0);
                sendDelayed(ack, getAckRttDelay(senderIdx), "port$o", senderIdx);
            }
        }
        else {
            if (counted) {
                totalCollisions++;
            }
        }

        updateChannelState();
        recordTrace(senderIdx, collided ? "TX_END_COLL" : "TX_END_OK", txId);
        recordTrace(-1, (currentChannelState == 0) ? "CH_IDLE" : ((currentChannelState == 1) ? "CH_TX" : "CH_COLL"), txId);

        if (broadcastSignals) {
            broadcastToOthers(frame, senderIdx);
        }
    }
    else if (sig == JAM_END) {
        auto it = activeTxCounted.find(txId);
        bool counted = false;
        if (it != activeTxCounted.end()) {
            counted = it->second;
            activeTxCounted.erase(it);
        }

        collidedTxIds.erase(txId);
        if (counted) {
            totalCollisions++;
        }

        updateChannelState();
        recordTrace(senderIdx, "JAM_END", txId);
        recordTrace(-1, (currentChannelState == 0) ? "CH_IDLE" : "CH_COLL", txId);

        if (broadcastSignals) {
            broadcastToOthers(frame, senderIdx);
        }
    }
    else {
        throw cRuntimeError("SharedChannel received unexpected signalType %d", sig);
    }

    delete frame;
}

void SharedChannel::finish()
{
    simtime_t warmup = getSimulation()->getWarmupPeriod();
    double measureDur = std::max(1e-9, (simTime() - warmup).dbl());
    double tf = frameDuration.dbl();
    double measuredG = (totalAttempts * tf) / measureDur;
    double throughputS = (totalSuccess * tf) / measureDur;
    double collRate = (totalAttempts > 0) ? ((double)totalCollisions / totalAttempts) : 0.0;
    double normalizedA = (tf > 0) ? (maxPropDelay.dbl() / tf) : 0.0;
    double normalizedAMean = (tf > 0) ? (meanPropDelaySec / tf) : 0.0;
    double meanSuccessDelayMs = (totalMeasuredSuccess > 0)
        ? ((sumSuccessDelaySec / totalMeasuredSuccess) * 1000.0)
        : -1.0;
    long totalDroppedFrames = totalMaxRetryDrops + totalQueueDrops;
    long completedFrames = totalMeasuredSuccess + totalDroppedFrames;
    double packetLossRate = (completedFrames > 0)
        ? ((double)totalDroppedFrames / completedFrames)
        : 0.0;
    double queueDropRate = (completedFrames > 0)
        ? ((double)totalQueueDrops / completedFrames)
        : 0.0;
    double maxRetryDropRate = (completedFrames > 0)
        ? ((double)totalMaxRetryDrops / completedFrames)
        : 0.0;

    double jainSum = 0.0, jainSumSq = 0.0;
    long hostMin = hostSuccess.empty() ? 0 : hostSuccess[0];
    long hostMax = hostSuccess.empty() ? 0 : hostSuccess[0];
    for (long c : hostSuccess) {
        jainSum += static_cast<double>(c);
        jainSumSq += static_cast<double>(c) * static_cast<double>(c);
        if (c < hostMin) hostMin = c;
        if (c > hostMax) hostMax = c;
    }
    double jainFairness = (jainSumSq > 0.0 && !hostSuccess.empty())
        ? ((jainSum * jainSum) / (static_cast<double>(hostSuccess.size()) * jainSumSq))
        : 0.0;

    recordScalar("targetG", targetG);
    recordScalar("numHosts", gateSize("port"));
    recordScalar("jainFairness", jainFairness);
    recordScalar("hostSuccessMin", hostMin);
    recordScalar("hostSuccessMax", hostMax);
    recordScalar("measuredG", measuredG);
    recordScalar("throughputS", throughputS);
    recordScalar("collisionRate", collRate);
    recordScalar("totalAttempts", totalAttempts);
    recordScalar("totalSuccess", totalSuccess);
    recordScalar("totalCollisions", totalCollisions);
    recordScalar("totalGeneratedFrames", totalGeneratedFrames);
    recordScalar("totalMeasuredSuccess", totalMeasuredSuccess);
    recordScalar("totalRetransmissions", totalRetransmissions);
    recordScalar("totalDroppedFrames", totalDroppedFrames);
    recordScalar("totalQueueDrops", totalQueueDrops);
    recordScalar("totalMaxRetryDrops", totalMaxRetryDrops);
    recordScalar("meanSuccessDelayMs", meanSuccessDelayMs);
    recordScalar("packetLossRate", packetLossRate);
    recordScalar("queueDropRate", queueDropRate);
    recordScalar("maxRetryDropRate", maxRetryDropRate);
    recordScalar("measureDuration", measureDur);
    recordScalar("propDelaySec", maxPropDelay.dbl());
    recordScalar("frameDurationSec", tf);
    recordScalar("normalizedA", normalizedA);
    recordScalar("useLinearBus", useLinearBus ? 1 : 0);
    recordScalar("busLengthMeters", busLength);
    recordScalar("maxPropDelaySec", maxPropDelay.dbl());
    recordScalar("meanPropDelaySec", meanPropDelaySec);
    recordScalar("normalizedAMean", normalizedAMean);

    if (traceOut.is_open()) {
        traceOut.close();
    }
}

void SharedChannel::refreshDisplay() const
{
    const char *label = "IDLE";
    const char *color = "#2ecc71";
    if (currentChannelState == 1) {
        label = "BUSY (TX)";
        color = "#f1c40f";
    }
    else if (currentChannelState == 2) {
        label = "COLLISION";
        color = "#e74c3c";
    }
    char buf[128];
    snprintf(buf, sizeof(buf), "%s | %s (A=%ld S=%ld C=%ld)",
             par("protocolName").stringValue(), label,
             totalAttempts, totalSuccess, totalCollisions);
    getDisplayString().setTagArg("t", 0, buf);
    getDisplayString().setTagArg("t", 2, color);
}

} // namespace csmacd_aloha
