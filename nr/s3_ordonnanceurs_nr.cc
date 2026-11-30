/*
 * Scénario 3 (NR) — ordonnanceurs RR / PF / MT en descendant.
 * Mêmes terminaux que s3_ordonnanceurs.cc (LTE) : 20 UE à 1,5 m, 10 le long du quai (y = 30)
 * et 10 dans les allées du parc, chacun recevant 30 Mbit/s UDP. 1 gNodeB.
 *
 *   RR -> NrMacSchedulerTdmaRR   PF -> NrMacSchedulerTdmaPF   MT -> NrMacSchedulerTdmaMR
 *
 *   ./ns3 run "s3_ordonnanceurs_nr --sched=PF --run=1"
 *
 * Voir l'état dans nr/README_NR.md.
 */
#include "nr-port-common.h"

using namespace ns3;
using namespace portnr;

int
main(int argc, char* argv[])
{
    std::string sched = "PF";
    uint32_t run = 1;
    uint32_t numerology = 1;
    bool ofdma = false;
    double simTime = 30.0;
    std::string outDir = "../../results_nr";
    // Pour comparer descendant seul à LTE, on privilégie la part DL du motif
    std::string tdd = "DL|DL|DL|F|UL|UL|DL|DL|DL|UL|";

    CommandLine cmd(__FILE__);
    cmd.AddValue("sched", "RR, PF ou MT", sched);
    cmd.AddValue("run", "graine (RngRun)", run);
    cmd.AddValue("numerology", "numérologie NR (0..3)", numerology);
    cmd.AddValue("ofdma", "true = variantes OFDMA (sinon TDMA)", ofdma);
    cmd.AddValue("tdd", "motif TDD", tdd);
    cmd.AddValue("simTime", "durée (s)", simTime);
    cmd.AddValue("outDir", "dossier de sortie", outDir);
    cmd.Parse(argc, argv);

    std::string nrSched;
    if (sched == "RR")
    {
        nrSched = "RR";
    }
    else if (sched == "PF")
    {
        nrSched = "PF";
    }
    else if (sched == "MT")
    {
        nrSched = "MR"; // max rate : équivalent NR du max-throughput
    }
    else
    {
        NS_FATAL_ERROR("sched doit valoir RR, PF ou MT");
    }

    SetSeed(run);
    BuildContainers();

    NrConfig cfg;
    cfg.numerology = numerology;
    cfg.sched = std::string(ofdma ? "Ofdma" : "Tdma") + nrSched;
    cfg.tddPattern = tdd;

    Scenario s;
    SetupInfra(s, cfg);

    std::vector<uint32_t> ues;
    for (int i = 0; i < 10; ++i)
    {
        ues.push_back(AddUe(s, "quai_" + std::to_string(i + 1), "quai",
                            Vector(30.0 + i * (870.0 / 9.0), 30, 1.5)));
    }
    for (int i = 0; i < 10; ++i)
    {
        // allées entre blocs : x = 65 + 100 i ; y répartis de 180 à 465 m
        ues.push_back(AddUe(s, "parc_" + std::to_string(i + 1), "parc",
                            Vector(65.0 + 100.0 * i, 180.0 + i * (285.0 / 9.0), 1.5)));
    }
    FinishInstall(s);

    const double t0 = std::max(1.0, AttachDoneTime(s));
    const double t1 = t0 + simTime;
    for (uint32_t u : ues)
    {
        AddFlow(s, u, "donnees", "DL", 30000, 1400, t0, t1);
    }

    RunAndWrite(s, t1 + 1.0, outDir, "s3", sched + "_run" + std::to_string(run), "s3_nr", sched,
                run);
    return 0;
}
