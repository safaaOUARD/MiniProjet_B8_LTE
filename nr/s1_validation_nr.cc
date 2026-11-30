/*
 * Scénario 1 (NR) — validation, effet des piles de conteneurs.
 * Mêmes terminaux que s1_validation.cc (LTE) : 2 grues (vidéo 8 Mbit/s UL + commande 80 kbit/s DL),
 * 2 caméras (3 Mbit/s UL), 1 capteur IoT (0,8 kbit/s UL), 1 gNodeB, 30 s.
 *
 *   ./ns3 run "s1_validation_nr --containers=1 --run=1 --outDir=../../results_nr"
 *
 * Voir l'état dans nr/README_NR.md.
 */
#include "nr-port-common.h"

using namespace ns3;
using namespace portnr;

int
main(int argc, char* argv[])
{
    uint32_t containers = 1;
    uint32_t run = 1;
    uint32_t numerology = 1;
    double simTime = 30.0;
    std::string outDir = "../../results_nr";
    std::string sched = "TdmaPF";
    std::string tdd = "DL|DL|DL|F|UL|UL|UL|UL|UL|UL|";

    CommandLine cmd(__FILE__);
    cmd.AddValue("containers", "1 = avec piles de conteneurs, 0 = terrain dégagé", containers);
    cmd.AddValue("run", "graine (RngRun)", run);
    cmd.AddValue("numerology", "numérologie NR (0..3)", numerology);
    cmd.AddValue("sched", "ordonnanceur NR (TdmaPF, TdmaRR, OfdmaPF...)", sched);
    cmd.AddValue("tdd", "motif TDD", tdd);
    cmd.AddValue("simTime", "durée (s)", simTime);
    cmd.AddValue("outDir", "dossier de sortie", outDir);
    cmd.Parse(argc, argv);

    SetSeed(run);
    if (containers)
    {
        BuildContainers();
    }

    NrConfig cfg;
    cfg.containers = containers;
    cfg.numerology = numerology;
    cfg.sched = sched;
    cfg.tddPattern = tdd;

    Scenario s;
    SetupInfra(s, cfg);

    // positions relevées dans results/s1/*_ues.csv (version LTE)
    const uint32_t sts = AddUe(s, "grue_quai_STS", "grue", Vector(450, 30, 20));
    const uint32_t rtg = AddUe(s, "grue_parc_RTG", "grue", Vector(315, 275, 12));
    const uint32_t cam1 = AddUe(s, "camera_quai", "camera", Vector(700, 40, 6));
    const uint32_t cam2 = AddUe(s, "camera_parc", "camera", Vector(765, 465, 6));
    const uint32_t iot = AddUe(s, "capteur_reefer", "iot", Vector(615, 275, 2.5));
    FinishInstall(s);

    const double t0 = std::max(1.0, AttachDoneTime(s));
    const double t1 = t0 + simTime;
    for (uint32_t g : {sts, rtg})
    {
        AddFlow(s, g, "video", "UL", 8000, 1200, t0, t1);
        AddFlow(s, g, "commande", "DL", 80, 100, t0, t1);
    }
    AddFlow(s, cam1, "video", "UL", 3000, 1200, t0, t1);
    AddFlow(s, cam2, "video", "UL", 3000, 1200, t0, t1);
    AddFlow(s, iot, "telemetrie", "UL", 0.8, 100, t0, t1);

    const std::string config = containers ? "avec_conteneurs" : "sans_conteneurs";
    RunAndWrite(s, t1 + 1.0, outDir, "s1", config + "_run" + std::to_string(run), "s1_nr", config,
                run);
    return 0;
}
