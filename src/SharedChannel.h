#ifndef __CSMACD_ALOHA_SHAREDCHANNEL_H
#define __CSMACD_ALOHA_SHAREDCHANNEL_H

#include <fstream>
#include <map>
#include <set>
#include <string>
#include <vector>
#include <omnetpp.h>

using namespace omnetpp;

namespace csmacd_aloha {

class SharedChannel : public cSimpleModule
{
  private:
    simtime_t propDelay;
    simtime_t frameDuration;
    double targetG = 0.0;
    bool broadcastSignals = false;
    bool sendAck = false;
    bool useLinearBus = false;
    double busLength = 1000.0;
    double propagationSpeed = 2e8;
    simtime_t maxPropDelay;
    double meanPropDelaySec = 0.0;
    std::vector<simtime_t> posDelay;

    std::map<long, bool> activeTxCounted; // txId -> startedAfterWarmup
    std::set<long> collidedTxIds;

    long totalAttempts = 0;
    long totalSuccess = 0;
    long totalCollisions = 0;
    std::vector<long> hostSuccess;
    long totalGeneratedFrames = 0;
    long totalMeasuredSuccess = 0;
    long totalRetransmissions = 0;
    long totalMaxRetryDrops = 0;
    long totalQueueDrops = 0;
    double sumSuccessDelaySec = 0.0;
    long currentChannelState = 0; // 0=IDLE, 1=TX, 2=COLLISION

    bool enableTrace = false;
    simtime_t traceEndTime;
    std::ofstream traceOut;

    simsignal_t channelStateSignal;

  public:
    void recordTrace(int nodeId, const char *eventName, long txId = -1, double extraMs = 0.0);
    void recordFrameGenerated(simtime_t genTime);
    void recordFrameRetransmission();
    void recordFrameSuccessDelay(simtime_t genTime, double delaySec);
    void recordMaxRetryDrop(simtime_t genTime);
    void recordQueueOverflowDrop(simtime_t genTime);

  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;
    virtual void refreshDisplay() const override;

    simtime_t getPropDelay(int srcIdx, int dstIdx) const;
    simtime_t getAckRttDelay(int nodeIdx) const;
    void broadcastToOthers(cPacket *pkt, int senderIdx);
    void updateChannelState();
};

} // namespace csmacd_aloha

#endif
