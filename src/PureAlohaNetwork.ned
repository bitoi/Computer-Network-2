package csmacd_aloha;

network PureAlohaNetwork
{
    parameters:
        int numHosts = default(20);
        double frameDuration @unit(s) = default(1ms);
        double propDelay @unit(s) = default(0s);
        bool useLinearBus = default(false);
        double busLength @unit(m) = default(30000m);
        double targetG = default(0.5);
        @display("bgb=780,360");

    submodules:
        bus: SharedChannel {
            propDelay = parent.propDelay;
            frameDuration = parent.frameDuration;
            targetG = parent.targetG;
            broadcastSignals = false;
            useLinearBus = parent.useLinearBus;
            busLength = parent.busLength;
            protocolName = "Pure ALOHA";
            @display("p=380,250");
        }
        host[numHosts]: AlohaHost {
            numHosts = parent.numHosts;
            frameDuration = parent.frameDuration;
            targetG = parent.targetG;
            @display("p=65,105,r,70");
        }

    connections:
        for i=0..numHosts-1 {
            host[i].port <--> { @display("ls=#7f8c8d,1"); } <--> bus.port++;
        }
}
