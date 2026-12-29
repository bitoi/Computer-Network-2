package csmacd_aloha;

simple SharedChannel
{
    parameters:
        double propDelay @unit(s) = default(0s);
        double frameDuration @unit(s) = default(1ms);
        double targetG = default(0.5);
        bool broadcastSignals = default(false);
        bool sendAck = default(false);
        bool useLinearBus = default(false);
        double busLength @unit(m) = default(30000m);
        double propagationSpeed = default(2e8);
        bool enableTrace = default(false);
        string traceFile = default("");
        double traceEndTime @unit(s) = default(40ms);
        string protocolName = default("Unknown");

        @signal[channelState](type=long);
        @statistic[channelState](source=channelState; title="Channel state"; enum="IDLE=0,TX=1,COLLISION=2"; record=vector?);
        @display("b=660,16,rect,#4a90d9,#2c3e50,2;t=,b");

    gates:
        inout port[];
}
