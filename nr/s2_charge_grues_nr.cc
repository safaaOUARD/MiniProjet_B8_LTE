/*
 * Scénario 2 (NR) — charge montante des grues : combien de grues télécommandées une cellule
 * de 10 MHz peut-elle servir ? Mêmes terminaux que s2_charge_grues.cc (LTE) : n grues
 * alternées STS / RTG (vidéo UL à rateMbps + commande DL 80 kbit/s) + 2 caméras (3 Mbit/s UL).
 *
 *   ./ns3 run "s2_charge_grues_nr --nCranes=6 --rateMbps=8 --run=1"
 *
 * La capacité montante dépend fortement du motif TDD (--tdd) : c'est LA différence de fond
 * avec la bande 7 FDD du LTE, à discuter dans le rapport. Voir l'état dans nr/README_NR.md.
 */
#include "nr-port-common.h"

using namespace ns3;
using namespace portnr;

int
main(int argc, char* argv[])
{
    uint32_t nCranes = 5;
    double rateMbps = 8.0;
    uint32_t run = 1;
    uint32_t numerology = 1;
    double simTime = 30.0;
    double appStart = 1.0;
    std::string outDir = "../../results_nr";
    std::string sched = "TdmaPF";
    std::string tdd = "DL|DL|DL|F|UL|UL|UL|UL|UL|UL|";

    CommandLine cmd(__FILE__);
    cmd.AddValue("nCranes", "nombre de grues dans la cellule (1..10)", nCranes);
    cmd.AddValue("rateMbps", "débit vidéo montant par grue (Mbit/s)", rateMbps);
    cmd.AddValue("run", "graine (RngRun)", run);
    cmd.AddValue("numerology", "numérologie NR (0..3)", numerology);
    cmd.AddValue("sched", "ordonnanceur NR", sched);
    cmd.AddValue("tdd", "motif TDD", tdd);
    cmd.AddValue("simTime", "durée (s)", simTime);
    cmd.AddValue("appStart", "début du trafic (s), après l'attachement des UE", appStart);
    cmd.AddValue("outDir", "dossier de sortie", outDir);
    cmd.Parse(argc, argv);

    SetSeed(run);
    BuildContainers();

    NrConfig cfg;
    cfg.numerology = numerology;
    cfg.sched = sched;
    cfg.tddPattern = tdd;

    Scenario s;
    SetupInfra(s, cfg);

    // positions relevées dans results/s2/*_ues.csv (version LTE) : STS le long du quai (y = 30),
    // RTG dans les allées du parc ; les grues sont ajoutées en alternant STS, RTG, STS, RTG...
    const Vector sts[5] = {Vector(440, 30, 20), Vector(560, 30, 20), Vector(320, 30, 20),
                           Vector(680, 30, 20), Vector(200, 30, 20)};
    const Vector rtg[5] = {Vector(465, 275, 12), Vector(565, 180, 12), Vector(365, 375, 12),
                           Vector(665, 275, 12), Vector(265, 180, 12)};
    std::vector<uint32_t> cranes;
    for (uint32_t i = 0; i < nCranes && i < 10; ++i)
    {
        const bool isSts = (i % 2 == 0);
        const std::string type = isSts ? "grue_STS" : "grue_RTG";
        const Vector pos = isSts ? sts[i / 2] : rtg[i / 2];
        cranes.push_back(AddUe(s, type + "_" + std::to_string(i + 1), type, pos));
    }
    const uint32_t cam1 = AddUe(s, "camera_quai_1", "camera", Vector(300, 40, 6));
    const uint32_t cam2 = AddUe(s, "camera_quai_2", "camera", Vector(700, 40, 6));
    FinishInstall(s);

    const double t0 = std::max(appStart, AttachDoneTime(s));
    const double t1 = t0 + simTime;
    for (uint32_t c : cranes)
    {
        AddFlow(s, c, "video", "UL", rateMbps * 1000.0, 1200, t0, t1);
        AddFlow(s, c, "commande", "DL", 80, 100, t0, t1);
    }
    AddFlow(s, cam1, "video", "UL", 3000, 1200, t0, t1);
    AddFlow(s, cam2, "video", "UL", 3000, 1200, t0, t1);

    std::ostringstream cfgName;
    cfgName << "r" << rateMbps << "_n" << nCranes; // ex. r15_n10, comme en LTE
    RunAndWrite(s, t1 + 1.0, outDir, "s2", cfgName.str() + "_run" + std::to_string(run), "s2_nr",
                cfgName.str(), run, rateMbps, nCranes);
    return 0;
}
