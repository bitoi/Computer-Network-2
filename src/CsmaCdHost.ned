package csmacd_aloha;

simple CsmaCdHost
{
    parameters:
        int numHosts;
        double frameDuration @unit(s) = default(1ms);
        double jamDuration @unit(s) = default(0.20ms);
        double propDelay @unit(s) = default(0.15ms);
        double ifgDuration @unit(s) = default(0.096ms);
        double targetG = default(1.0);
        bool useBackoff = default(true);
        double slotTime @unit(s) = default(0.30ms);
        int maxRetries = default(16);
        int maxBackoffExp = default(10);
        int queueCapacity = default(10);
        @display("i=device/pc_s");

    gates:
        inout port;
}
