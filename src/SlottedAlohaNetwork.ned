package csmacd_aloha;

network SlottedAlohaNetwork
{
    parameters:
        int numHosts = default(20);
        double frameDuration @unit(s) = default(1ms);
        double slotDuration @unit(s) = default(1.02ms);
        double propDelay @unit(s) = default(0.005ms);
        bool useLinearBus = default(true);
        double busLength @unit(m) = default(1000m);
        double targetG = default(0.3);
        @display("bgb=780,360");

    submodules:
        bus: SharedChannel {
            propDelay = parent.propDelay;
            frameDuration = parent.frameDuration;
            targetG = parent.targetG;
            broadcastSignals = false;
            sendAck = true;
            useLinearBus = parent.useLinearBus;
            busLength = parent.busLength;
            protocolName = "Slotted ALOHA";
            @display("p=380,250");
        }
        host[numHosts]: AlohaHost {
            numHosts = parent.numHosts;
            frameDuration = parent.frameDuration;
            slotDuration = parent.slotDuration;
            targetG = parent.targetG;
            useBackoff = true;
            @display("p=65,105,r,70");
        }

    connections:
        for i=0..numHosts-1 {
            host[i].port <--> { @display("ls=#e67e22,1"); } <--> bus.port++;
        }
}
