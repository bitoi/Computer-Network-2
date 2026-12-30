package csmacd_aloha;

simple AlohaHost
{
    parameters:
        int numHosts;
        double frameDuration @unit(s) = default(1ms);
        double slotDuration @unit(s) = default(0s); // 0s = Pure ALOHA, >0s = Slotted ALOHA
        double targetG = default(0.5);
        bool useBackoff = default(true);
        double ackTimeout @unit(s) = default(0.015ms);
        int maxRetries = default(15);
        int maxBackoffExp = default(10);
        int queueCapacity = default(10);
        @display("i=device/pc_s");

    gates:
        inout port;
}
