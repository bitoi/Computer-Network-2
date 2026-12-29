package csmacd_aloha;

network CsmaCdNetwork
{
    parameters:
        int numHosts = default(20);
        double frameDuration @unit(s) = default(1ms);
        double propDelay @unit(s) = default(0.15ms);
        double jamDuration @unit(s) = default(0.20ms);
        bool useLinearBus = default(false);
        double busLength @unit(m) = default(30000m);
        double targetG = default(1.0);
        @display("bgb=780,360");

    submodules:
        bus: SharedChannel {
            propDelay = parent.propDelay;
            frameDuration = parent.frameDuration;
            targetG = parent.targetG;
            broadcastSignals = true;
            useLinearBus = parent.useLinearBus;
            busLength = parent.busLength;
            protocolName = "CSMA/CD";
            @display("p=380,250");
        }
        host[numHosts]: CsmaCdHost {
            numHosts = parent.numHosts;
            frameDuration = parent.frameDuration;
            propDelay = parent.propDelay;
            jamDuration = parent.jamDuration;
            targetG = parent.targetG;
            @display("p=65,105,r,70");
        }

    connections:
        for i=0..numHosts-1 {
            host[i].port <--> { @display("ls=#34495e,1"); } <--> bus.port++;
        }
}
