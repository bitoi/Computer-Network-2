#ifndef __CSMACD_ALOHA_ALOHAHOST_H
#define __CSMACD_ALOHA_ALOHAHOST_H

#include <deque>
#include <omnetpp.h>

using namespace omnetpp;

namespace csmacd_aloha {

class SharedChannel;

class AlohaHost : public cSimpleModule
{
  private:
    enum HostState {
        IDLE = 0,
        TRANSMITTING = 1,
        WAIT_ACK = 2,
        BACKOFF = 3,
        WAITING_SLOT = 4
    };

    static long globalTxCounter;

    int numHosts = 1;
    simtime_t frameDuration;
    simtime_t slotDuration;
    bool isSlotted = false;
    double targetG = 0.5;
    double meanIA = 1.0;
    bool useBackoff = true;
    simtime_t ackTimeout;
    int maxRetries = 15;
    int maxBackoffExp = 4;
    int queueCapacity = 10;

    HostState state = IDLE;
    long currentTxId = -1;
    simtime_t frameGenTime = SIMTIME_ZERO;
    int retryCount = 0;

    std::deque<simtime_t> txQueue;
    long retransmissions = 0;
    long droppedFrames = 0;
    long queueDrops = 0;

    cMessage *txTriggerEvent = nullptr;
    cMessage *slotTxEvent = nullptr;
    cMessage *endTxEvent = nullptr;
    cMessage *ackTimeoutEvent = nullptr;
    cMessage *backoffEvent = nullptr;
    SharedChannel *bus = nullptr;

  public:
    virtual ~AlohaHost() override;

  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;
    virtual void refreshDisplay() const override;

    simtime_t nextSlotBoundary(simtime_t t) const;
    void beginServingFrame(simtime_t genTime);
    void finishCurrentFrame();
    void startTransmission();
};

} // namespace csmacd_aloha

#endif
