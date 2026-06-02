// =============================================================
//  STPNetwork.ned
//  Mô phỏng Spanning Tree Protocol (STP) – INET 4.5 / OMNeT++ 6.x
//
//  Sơ đồ vật lý (có vòng lặp):
//
//         PC1                        PC2
//          |                          |
//       [SwitchA] <-----------> [SwitchC]
//    Priority=4096             Priority=32768
//       (Root)                      |
//          |                        |
//       [SwitchB] <-----------> (cổng STP BLOCK tại đây)
//    Priority=8192
//
//  Kết quả STP mong đợi:
//    • SwitchA  → Root Bridge (priority thấp nhất)
//    • Cổng SwitchB–SwitchC hoặc SwitchC–SwitchB → BLOCKING
//    • Luồng dữ liệu: PC1 → SwitchA → SwitchC → PC2
// =============================================================

package stpsim;

import inet.node.ethernet.EthernetSwitch;
import inet.node.inet.StandardHost;
import inet.common.misc.ThruputMeteringChannel;

network STPNetwork
{
    parameters:
        @display("bgb=720,520;bgi=background/terrain,s");

    types:
        // Kênh Ethernet 100 Mbps, delay 0.1 ms
        channel Eth100M extends inet.node.ethernet.EthernetLink
        {
            datarate = 100Mbps;
            delay    = 0.1ms;
        }

    submodules:

        // ── Máy tính đầu cuối ─────────────────────────────
        PC1: StandardHost {
            @display("p=120,80;i=device/laptop;is=l");
        }
        PC2: StandardHost {
            @display("p=600,80;i=device/laptop;is=l");
        }

        // ── Switch A : Root Bridge (priority 4096) ────────
        SwitchA: EthernetSwitch {
            @display("p=200,280;i=device/switch;is=l");
            parameters:
                hasStatus = true;
        }

        // ── Switch B : priority 8192 ──────────────────────
        SwitchB: EthernetSwitch {
            @display("p=360,420;i=device/switch;is=l");
            parameters:
                hasStatus = true;
        }

        // ── Switch C : priority 32768 ─────────────────────
        SwitchC: EthernetSwitch {
            @display("p=520,280;i=device/switch;is=l");
            parameters:
                hasStatus = true;
        }

    connections allowunconnected:

        // PC1 ↔ SwitchA
        PC1.ethg++ <--> Eth100M <--> SwitchA.ethg++;

        // PC2 ↔ SwitchC
        PC2.ethg++ <--> Eth100M <--> SwitchC.ethg++;

        // SwitchA ↔ SwitchB
        SwitchA.ethg++ <--> Eth100M <--> SwitchB.ethg++;

        // SwitchA ↔ SwitchC
        SwitchA.ethg++ <--> Eth100M <--> SwitchC.ethg++;

        // SwitchB ↔ SwitchC  ← cổng này STP sẽ BLOCK để phá vòng lặp
        SwitchB.ethg++ <--> Eth100M <--> SwitchC.ethg++;
}
