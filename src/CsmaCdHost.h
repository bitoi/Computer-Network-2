#ifndef __CSMACD_ALOHA_CSMACDHOST_H
#define __CSMACD_ALOHA_CSMACDHOST_H

#include <deque>
#include <omnetpp.h>

using namespace omnetpp;

namespace csmacd_aloha {

class SharedChannel;

class CsmaCdHost : public cSimpleModule
{
  private:
    enum HostState {
        IDLE = 0,
        WAITING_IDLE = 1,
        TRANSMITTING = 2,
        JAMMING = 3,
        BACKOFF = 4,
        IFG = 5
    };

    static long globalTxCounter;
    // Arrivals use their own RNG stream so that all protocols see identical arrivals for the same N, G and seed
    static constexpr int ARRIVAL_RNG = 1;

    int numHosts = 1;
    simtime_t frameDuration;
    simtime_t jamDuration;
    simtime_t propDelay;
    simtime_t ifgDuration;
    simtime_t slotTime;
    double targetG = 1.0;
    double meanIA = 1.0;
    bool useBackoff = true;
    int maxRetries = 16;
    int maxBackoffExp = 10;
    int queueCapacity = 10;

    HostState state = IDLE;
    int activeRxCount = 0;
    simtime_t idleSince = SIMTIME_ZERO; // when this station last saw the medium become idle
    long currentTxId = -1;
    simtime_t frameGenTime = SIMTIME_ZERO;
    int retryCount = 0;

    std::deque<simtime_t> txQueue;
    int queueLen = 0;
    long collisionsDetected = 0;
    long retransmissions = 0;
    long droppedFrames = 0;
    long queueDrops = 0;

    cMessage *txTriggerEvent = nullptr;
    cMessage *endTxEvent = nullptr;
    cMessage *endJamEvent = nullptr;
    cMessage *backoffEvent = nullptr;
    cMessage *ifgEndEvent = nullptr;
    SharedChannel *bus = nullptr;

  public:
    virtual ~CsmaCdHost() override;

  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;
    virtual void refreshDisplay() const override;

    void beginServingFrame(simtime_t genTime);
    void finishCurrentFrame();
    void tryTransmit();
    void startTransmission();
    void abortWithJam();
};

} // namespace csmacd_aloha

#endif
