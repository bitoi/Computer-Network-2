package csmacd_aloha;

simple CsmaCdHost
{
    parameters:
        int numHosts;
        double frameDuration @unit(s) = default(1ms);
        double jamDuration @unit(s) = default(0.0032ms);
        double propDelay @unit(s) = default(0.005ms);
        double ifgDuration @unit(s) = default(0.0096ms);
        double targetG = default(1.0);
        bool useBackoff = default(true);
        double slotTime @unit(s) = default(0.0512ms);
        int maxRetries = default(16);
        int maxBackoffExp = default(10);
        int queueCapacity = default(10);
        @display("i=device/pc_s");

    gates:
        inout port;
}
