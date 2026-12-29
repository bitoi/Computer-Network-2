namespace csmacd_aloha;

enum MacSignalType {
    DATA_START = 0;
    DATA_END   = 1;
    JAM_START  = 2;
    JAM_END    = 3;
    ACK        = 4;
};

packet MacFrame {
    int signalType @enum(MacSignalType);
    int srcId;
    long txId;
    simtime_t frameDuration;
}
