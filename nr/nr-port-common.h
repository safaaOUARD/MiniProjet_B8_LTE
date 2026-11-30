/*
 * Mini-projet B8 — version 5G NR (5G-LENA) de la bibliothèque commune de simulation.
 *
 * Reprend le terminal du chapitre 7 (1 km x 0,5 km, 2 x 19 blocs de conteneurs, mâts de 25 m
 * le long du quai y = 0) et écrit des CSV dans le MÊME format que la version LTE, pour que
 * scripts/compare_lte_nr.py compare les deux technologies colonne par colonne.
 *
 * Compile avec ns-3.42 + 5G-LENA v3.3.1 (voir nr/README_NR.md pour l'état). L'API de 5G-LENA change
 * entre versions ; les points sensibles sont marqués  // [VERIF].
 */
#ifndef NR_PORT_COMMON_H
#define NR_PORT_COMMON_H

#include "ns3/antenna-module.h"
#include "ns3/applications-module.h"
#include "ns3/buildings-module.h"
#include "ns3/core-module.h"
#include "ns3/flow-monitor-module.h"
#include "ns3/internet-module.h"
#include "ns3/ipv4-flow-classifier.h"
#include "ns3/mobility-module.h"
#include "ns3/network-module.h"
#include "ns3/nr-module.h"
#include "ns3/point-to-point-module.h"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <map>
#include <sstream>
#include <string>
#include <sys/stat.h>
#include <vector>

namespace portnr
{
using namespace ns3;

// ---------------------------------------------------------------- géométrie du terminal
constexpr double kMastY = 70.0;  // mâts le long du quai
constexpr double kMastH = 25.0;  // hauteur des mâts
constexpr int kBlocksPerRow = 19;
constexpr double kBlockW = 30.0; // largeur (x)
constexpr double kBlockL = 160.0; // longueur (y)
constexpr double kBlockH = 13.0; // 5 EVP
constexpr double kAisle = 20.0;
constexpr double kRowY[2] = {100.0, 280.0};

/** Pose les 2 x 19 blocs de conteneurs. */
inline void
BuildContainers()
{
    for (int row = 0; row < 2; ++row)
    {
        for (int i = 0; i < kBlocksPerRow; ++i)
        {
            const double x0 = 25.0 + i * (kBlockW + kAisle);
            Ptr<Building> b = CreateObject<Building>();
            b->SetBoundaries(Box(x0, x0 + kBlockW, kRowY[row], kRowY[row] + kBlockL, 0.0, kBlockH));
            b->SetBuildingType(Building::Commercial);
            b->SetExtWallsType(Building::ConcreteWithWindows);
            b->SetNFloors(1);
        }
    }
}

/** n sites (1..3) alignés le long du quai, en x = 1000 (k + 0,5) / n. */
inline std::vector<Vector>
GnbPositions(uint32_t n)
{
    std::vector<Vector> p;
    for (uint32_t k = 0; k < n; ++k)
    {
        p.emplace_back(1000.0 * (k + 0.5) / n, kMastY, kMastH);
    }
    return p;
}

// ---------------------------------------------------------------- structures
struct FlowDesc
{
    uint32_t ue;
    std::string label;
    std::string type;
    std::string app;
    std::string dir; // "UL" ou "DL"
    uint16_t port;
    double offeredKbps;
    double startS;
    double stopS;
};

struct UeDesc
{
    std::string label;
    std::string type;
    Vector pos;
};

struct NrConfig
{
    uint32_t nGnb = 1;
    double centralFreqHz = 2.6e9; // même fréquence centrale que la bande 7 LTE
    double bandwidthHz = 10e6;    // 10 MHz, comme LTE
    uint16_t numerology = 1;      // 30 kHz
    double gnbPowerDbm = 43.0;
    double uePowerDbm = 23.0;
    // TdmaRR | TdmaPF | TdmaMR | OfdmaRR | OfdmaPF | OfdmaMR
    std::string sched = "TdmaPF";
    // NR est TDD : le motif fixe la part du montant (LTE bande 7 = FDD, 100 % montant)
    std::string tddPattern = "DL|DL|DL|F|UL|UL|UL|UL|UL|UL|";
    bool containers = true;
};

struct Scenario
{
    NodeContainer gnbNodes;
    NodeContainer ueNodes;
    Ptr<Node> remoteHost;
    std::vector<UeDesc> ues;
    std::vector<FlowDesc> flows;
    NetDeviceContainer gnbDevs;
    NetDeviceContainer ueDevs;
    Ipv4InterfaceContainer ueIfaces;
    Ptr<NrHelper> nrHelper;
    Ptr<NrPointToPointEpcHelper> epcHelper;
    OperationBandInfo band;
    BandwidthPartInfoPtrVector allBwps;
    Ipv4Address remoteAddr;
    uint16_t nextPort = 10000;
    NrConfig cfg;
};

// ---------------------------------------------------------------- infrastructure
/** Crée gNodeB, EPC 5G, bande, canal 3GPP UMa et scheduler. */
inline void
SetupInfra(Scenario& s, const NrConfig& cfg)
{
    s.cfg = cfg;
    // RLC : mêmes réglages que la version LTE (UM, tampon de 256 ko). Sans cela, 5G-LENA
    // utilise RLC_SM_ALWAYS (mode « saturation » de test) et le trafic UDP n'est pas transporté
    // correctement. À poser AVANT la création des helpers.
    Config::SetDefault("ns3::NrGnbRrc::EpsBearerToRlcMapping",
                       EnumValue(NrGnbRrc::RLC_UM_ALWAYS));
    Config::SetDefault("ns3::NrRlcUm::MaxTxBufferSize", UintegerValue(256 * 1024));
    s.nrHelper = CreateObject<NrHelper>();
    s.epcHelper = CreateObject<NrPointToPointEpcHelper>();
    Ptr<IdealBeamformingHelper> bf = CreateObject<IdealBeamformingHelper>();
    s.nrHelper->SetBeamformingHelper(bf);
    s.nrHelper->SetEpcHelper(s.epcHelper);

    // 1 CC, 1 BWP. Scénario UMa_Buildings = pertes 3GPP UMa + LOS/NLOS géométrique à travers les
    // blocs de conteneurs (BuildingsChannelConditionModel) ; UMa seul = LOS/NLOS probabiliste,
    // sans effet des piles (cas « sans conteneurs »). API de 5G-LENA 3.1 à 3.3.
    CcBwpCreator ccBwp;
    CcBwpCreator::SimpleOperationBandConf bandConf(cfg.centralFreqHz,
                                                   cfg.bandwidthHz,
                                                   1,
                                                   cfg.containers ? BandwidthPartInfo::UMa_Buildings
                                                                  : BandwidthPartInfo::UMa);
    s.band = ccBwp.CreateOperationBandContiguousCc(bandConf);
    s.nrHelper->InitializeOperationBand(&s.band);
    s.allBwps = CcBwpCreator::GetAllBwps({s.band});

    bf->SetBeamformingMethod(DirectPathBeamforming::GetTypeId());
    s.epcHelper->SetAttribute("S1uLinkDelay", TimeValue(MilliSeconds(0)));
    s.nrHelper->SetSchedulerTypeId(TypeId::LookupByName("ns3::NrMacScheduler" + cfg.sched));
    // MCS montant initial. Avec le défaut (0), un symbole ne porte que 8 octets : l'ordonnanceur
    // refuse tout DCI sous 12 octets, aucune donnée n'est émise, donc aucun SINR montant n'est
    // mesuré et le MCS reste à 0 (blocage dès ~7 UE, car les symboles sont alors répartis un par un).
    s.nrHelper->SetSchedulerAttribute("StartingMcsUl",
                                      UintegerValue(std::getenv("NR_START_MCS_UL")
                                                        ? std::atoi(std::getenv("NR_START_MCS_UL"))
                                                        : 10));
    // Même blocage en descendant avec beaucoup d'UE (S3 : 20 UE) : MCS initial plus élevé.
    s.nrHelper->SetSchedulerAttribute("StartingMcsDl",
                                      UintegerValue(std::getenv("NR_START_MCS_DL")
                                                        ? std::atoi(std::getenv("NR_START_MCS_DL"))
                                                        : 10));
    // Diagnostic SRS : NR_SRS=0 désactive l'envoi de SRS (UL en slots UL et F)
    if (const char* e = std::getenv("NR_SRS"))
    {
        const bool on = std::atoi(e) != 0;
        s.nrHelper->SetSchedulerAttribute("EnableSrsInUlSlots", BooleanValue(on));
        s.nrHelper->SetSchedulerAttribute("EnableSrsInFSlots", BooleanValue(on));
    }

    // Antennes : 1 x 1 côté UE, 2 x 2 côté gNodeB (gain proche d'une antenne LTE sectorielle)
    s.nrHelper->SetUeAntennaAttribute("NumRows", UintegerValue(1));
    s.nrHelper->SetUeAntennaAttribute("NumColumns", UintegerValue(1));
    s.nrHelper->SetUeAntennaAttribute("AntennaElement",
                                      PointerValue(CreateObject<IsotropicAntennaModel>()));
    s.nrHelper->SetGnbAntennaAttribute("NumRows", UintegerValue(2));
    s.nrHelper->SetGnbAntennaAttribute("NumColumns", UintegerValue(2));
    s.nrHelper->SetGnbAntennaAttribute("AntennaElement",
                                       PointerValue(CreateObject<IsotropicAntennaModel>()));
    s.nrHelper->SetGnbPhyAttribute("TxPower", DoubleValue(cfg.gnbPowerDbm));
    s.nrHelper->SetGnbPhyAttribute("Numerology", UintegerValue(cfg.numerology));
    s.nrHelper->SetGnbPhyAttribute("Pattern", StringValue(cfg.tddPattern));
    s.nrHelper->SetUePhyAttribute("TxPower", DoubleValue(cfg.uePowerDbm));

    s.gnbNodes.Create(cfg.nGnb);
    MobilityHelper mob;
    Ptr<ListPositionAllocator> gp = CreateObject<ListPositionAllocator>();
    for (const auto& v : GnbPositions(cfg.nGnb))
    {
        gp->Add(v);
    }
    mob.SetPositionAllocator(gp);
    mob.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    mob.Install(s.gnbNodes);
    BuildingsHelper::Install(s.gnbNodes);

    s.gnbDevs = s.nrHelper->InstallGnbDevice(s.gnbNodes, s.allBwps);
}

/** Déclare un terminal fixe (avant FinishInstall) ; renvoie son indice. */
inline uint32_t
AddUe(Scenario& s, const std::string& label, const std::string& type, Vector pos)
{
    s.ues.push_back({label, type, pos});
    return static_cast<uint32_t>(s.ues.size() - 1);
}

/** Espacement (ms) entre deux attachements ; variable d'environnement NR_ATTACH_MS (défaut 200). */
inline uint32_t
AttachSpacingMs()
{
    const char* e = std::getenv("NR_ATTACH_MS");
    return e ? static_cast<uint32_t>(std::atoi(e)) : 200;
}

inline void EnableRrcTrace();

/** Installe les UE, l'IP, l'attachement et le serveur applicatif (0,5 ms en SGi). */
inline void
FinishInstall(Scenario& s)
{
    s.ueNodes.Create(s.ues.size());
    MobilityHelper mob;
    Ptr<ListPositionAllocator> up = CreateObject<ListPositionAllocator>();
    for (const auto& u : s.ues)
    {
        up->Add(u.pos);
    }
    mob.SetPositionAllocator(up);
    mob.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    mob.Install(s.ueNodes);
    BuildingsHelper::Install(s.ueNodes);

    s.ueDevs = s.nrHelper->InstallUeDevice(s.ueNodes, s.allBwps);
    int64_t stream = 1;
    stream += s.nrHelper->AssignStreams(s.gnbDevs, stream);
    stream += s.nrHelper->AssignStreams(s.ueDevs, stream);
    for (auto it = s.gnbDevs.Begin(); it != s.gnbDevs.End(); ++it)
    {
        DynamicCast<NrGnbNetDevice>(*it)->UpdateConfig();
    }
    for (auto it = s.ueDevs.Begin(); it != s.ueDevs.End(); ++it)
    {
        DynamicCast<NrUeNetDevice>(*it)->UpdateConfig();
    }

    // Serveur applicatif relié au PGW (délai SGi 0,5 ms)
    NodeContainer rh;
    rh.Create(1);
    s.remoteHost = rh.Get(0);
    InternetStackHelper internet;
    internet.Install(rh);
    PointToPointHelper p2p;
    p2p.SetDeviceAttribute("DataRate", DataRateValue(DataRate("100Gb/s")));
    p2p.SetDeviceAttribute("Mtu", UintegerValue(2500));
    p2p.SetChannelAttribute("Delay", TimeValue(MicroSeconds(500)));
    Ptr<Node> pgw = s.epcHelper->GetPgwNode();
    NetDeviceContainer sgi = p2p.Install(pgw, s.remoteHost);
    Ipv4AddressHelper ipv4;
    ipv4.SetBase("1.0.0.0", "255.0.0.0");
    Ipv4InterfaceContainer ifs = ipv4.Assign(sgi);
    s.remoteAddr = ifs.GetAddress(1);
    Ipv4StaticRoutingHelper routing;
    Ptr<Ipv4StaticRouting> rhRoute =
        routing.GetStaticRouting(s.remoteHost->GetObject<Ipv4>());
    rhRoute->AddNetworkRouteTo(Ipv4Address("7.0.0.0"), Ipv4Mask("255.0.0.0"), 1);

    internet.Install(s.ueNodes);
    s.ueIfaces = s.epcHelper->AssignUeIpv4Address(NetDeviceContainer(s.ueDevs));
    for (uint32_t i = 0; i < s.ueNodes.GetN(); ++i)
    {
        Ptr<Ipv4StaticRouting> r = routing.GetStaticRouting(s.ueNodes.Get(i)->GetObject<Ipv4>());
        r->SetDefaultRoute(s.epcHelper->GetUeDefaultGatewayAddress(), 1);
    }
    // Attachement ÉCHELONNÉ : dans 5G-LENA 3.3, deux UE qui font leur accès aléatoire (RACH) au même
    // instant (ils attendent la même diffusion SIB2) se perturbent : un autre UE reçoit un « succès
    // RACH » qui ne le concerne pas et le RRC s'arrête sur « unexpected event in state ... ».
    // Un UE tous les 200 ms (> période SIB2) évite le chevauchement.
    if (std::getenv("NR_TRACE_RRC") != nullptr)
    {
        EnableRrcTrace(); // diagnostic : export NR_TRACE_RRC=1
    }
    // NUMÉROLOGIE : AttachToGnb() recopie la numérologie du gNodeB dans la PHY du UE au moment de
    // l'attachement. Si cet attachement a lieu après t = 0, la PHY du UE change de numérologie en
    // cours de simulation et ses cartes de slots deviennent incohérentes (NS_ASSERT dans
    // NrPhy::SlotAllocInfoExists, ignoré en build optimisé). On l'impose donc dès le départ.
    for (uint32_t i = 0; i < s.ueDevs.GetN(); ++i)
    {
        Ptr<NrUeNetDevice> ueDev = DynamicCast<NrUeNetDevice>(s.ueDevs.Get(i));
        for (uint32_t b = 0; b < ueDev->GetCcMapSize(); ++b)
        {
            ueDev->GetPhy(b)->SetNumerology(s.cfg.numerology);
        }
    }
    // AttachToGnb(UE, gNB) est publique ; le gNodeB le plus proche est choisi ici.
    const auto gp = GnbPositions(s.cfg.nGnb);
    for (uint32_t i = 0; i < s.ueDevs.GetN(); ++i)
    {
        uint32_t best = 0;
        double dBest = 1e18;
        for (uint32_t g = 0; g < gp.size(); ++g)
        {
            const Vector& u = s.ues[i].pos;
            const double d = std::pow(u.x - gp[g].x, 2) + std::pow(u.y - gp[g].y, 2) +
                             std::pow(u.z - gp[g].z, 2);
            if (d < dBest)
            {
                dBest = d;
                best = g;
            }
        }
        if (AttachSpacingMs() == 0)
        {
            // attachement immédiat, avant le début de la simulation (comportement des exemples)
            s.nrHelper->AttachToGnb(s.ueDevs.Get(i), s.gnbDevs.Get(best));
        }
        else
        {
            Simulator::Schedule(MilliSeconds(50 + AttachSpacingMs() * i),
                                &NrHelper::AttachToGnb,
                                s.nrHelper,
                                s.ueDevs.Get(i),
                                s.gnbDevs.Get(best));
        }
    }
}

/** Instant (s) à partir duquel tous les UE sont attachés ; démarrer le trafic après. */
inline double
AttachDoneTime(const Scenario& s)
{
    return 0.050 + 0.001 * AttachSpacingMs() * s.ueDevs.GetN() + 0.5; // 0,55 s si immédiat
}

/** Ajoute un flux UDP à débit constant (UL : UE -> serveur ; DL : serveur -> UE). */
inline void
AddFlow(Scenario& s, uint32_t ue, const std::string& app, const std::string& dir,
        double rateKbps, uint32_t pktSize, double startS, double stopS)
{
    const uint16_t port = s.nextPort++;
    const bool ul = (dir == "UL");
    Ptr<Node> srvNode = ul ? s.remoteHost : s.ueNodes.Get(ue);
    Ptr<Node> cliNode = ul ? s.ueNodes.Get(ue) : s.remoteHost;
    Address dst = InetSocketAddress(ul ? s.remoteAddr : s.ueIfaces.GetAddress(ue), port);

    UdpServerHelper server(port);
    ApplicationContainer sa = server.Install(srvNode);
    sa.Start(Seconds(startS));
    sa.Stop(Seconds(stopS));

    UdpClientHelper client(dst);
    client.SetAttribute("MaxPackets", UintegerValue(0xFFFFFFFF));
    client.SetAttribute("PacketSize", UintegerValue(pktSize));
    client.SetAttribute("Interval", TimeValue(Seconds(pktSize * 8.0 / (rateKbps * 1000.0))));
    ApplicationContainer ca = client.Install(cliNode);
    ca.Start(Seconds(startS));
    ca.Stop(Seconds(stopS));

    s.flows.push_back({ue, s.ues[ue].label, s.ues[ue].type, app, dir, port, rateKbps, startS, stopS});
}

// ---------------------------------------------------------------- sorties CSV
inline void
MakeDir(const std::string& d)
{
    // crée récursivement (suffisant pour outDir/sN)
    std::string cur;
    std::stringstream ss(d);
    std::string part;
    while (std::getline(ss, part, '/'))
    {
        cur += part + "/";
        mkdir(cur.c_str(), 0755);
    }
}

/** Percentile (0-1) d'un histogramme de délais FlowMonitor, en ms (borne haute du bin). */
inline double
HistPercentile(const Histogram& h, double q)
{
    double total = 0;
    for (uint32_t i = 0; i < h.GetNBins(); ++i)
    {
        total += h.GetBinCount(i);
    }
    if (total <= 0)
    {
        return 0;
    }
    double acc = 0;
    for (uint32_t i = 0; i < h.GetNBins(); ++i)
    {
        acc += h.GetBinCount(i);
        if (acc / total >= q)
        {
            return (h.GetBinStart(i) + h.GetBinWidth(i)) * 1000.0;
        }
    }
    return (h.GetBinStart(h.GetNBins() - 1) + h.GetBinWidth(h.GetNBins() - 1)) * 1000.0;
}

inline double
HistFractionAbove(const Histogram& h, double thresholdS)
{
    double total = 0;
    double above = 0;
    for (uint32_t i = 0; i < h.GetNBins(); ++i)
    {
        total += h.GetBinCount(i);
        if (h.GetBinStart(i) >= thresholdS)
        {
            above += h.GetBinCount(i);
        }
    }
    return total > 0 ? 100.0 * above / total : 0.0;
}

/** Écrit <prefix>_flows.csv au même format que la version LTE (mêmes colonnes). */
inline void
WriteFlowsCsv(const Scenario& s, Ptr<FlowMonitor> mon, Ptr<Ipv4FlowClassifier> cls,
              const std::string& prefix, const std::string& scen, const std::string& config,
              uint32_t run, double rateMbps, uint32_t nCranes)
{
    std::ofstream f(prefix + "_flows.csv");
    f << "scenario,config,run,rate_mbps,n_cranes,ue,label,type,app,dir,port,offered_kbps,"
         "tx_pkts,rx_pkts,loss_pct,thr_kbps,delay_ms,jitter_ms,p95_ms,p99_ms,pct_gt20ms\n";
    mon->CheckForLostPackets();
    const auto stats = mon->GetFlowStats();
    std::map<uint16_t, const FlowDesc*> byPort;
    for (const auto& fd : s.flows)
    {
        byPort[fd.port] = &fd;
    }
    for (const auto& kv : stats)
    {
        const Ipv4FlowClassifier::FiveTuple t = cls->FindFlow(kv.first);
        auto it = byPort.find(t.destinationPort);
        if (it == byPort.end())
        {
            continue; // trafic de signalisation
        }
        const FlowDesc& d = *it->second;
        const FlowMonitor::FlowStats& fs = kv.second;
        const double dur = d.stopS - d.startS;
        const double tx = fs.txPackets;
        const double rx = fs.rxPackets;
        const double loss = tx > 0 ? 100.0 * (tx - rx) / tx : 0.0;
        // charge utile seule (FlowMonitor compte l'en-tête IP 20 o + UDP 8 o), comme la version LTE
        const double payload = std::max(0.0, double(fs.rxBytes) - 28.0 * rx);
        const double thr = dur > 0 ? payload * 8.0 / dur / 1000.0 : 0.0;
        const double dly = rx > 0 ? fs.delaySum.GetSeconds() / rx * 1000.0 : 0.0;
        const double jit = rx > 1 ? fs.jitterSum.GetSeconds() / (rx - 1) * 1000.0 : 0.0;
        f << scen << ',' << config << ',' << run << ',' << rateMbps << ',' << nCranes << ','
          << d.ue << ',' << d.label << ',' << d.type << ',' << d.app << ',' << d.dir << ','
          << d.port << ',' << d.offeredKbps << ',' << tx << ',' << rx << ',' << loss << ','
          << thr << ',' << dly << ',' << jit << ','
          << HistPercentile(fs.delayHistogram, 0.95) << ','
          << HistPercentile(fs.delayHistogram, 0.99) << ','
          << HistFractionAbove(fs.delayHistogram, 0.020) << '\n';
    }
}

/** Écrit <prefix>_ues.csv (positions et distance au gNodeB le plus proche). */
inline void
WriteUesCsv(const Scenario& s, const std::string& prefix, const std::string& scen,
            const std::string& config, uint32_t run)
{
    std::ofstream f(prefix + "_ues.csv");
    f << "scenario,config,run,ue,label,type,x,y,z,dist_gnb_m\n";
    const auto gp = GnbPositions(s.cfg.nGnb);
    for (uint32_t i = 0; i < s.ues.size(); ++i)
    {
        const Vector& p = s.ues[i].pos;
        double dmin = 1e18;
        for (const auto& g : gp)
        {
            dmin = std::min(dmin, std::sqrt(std::pow(p.x - g.x, 2) + std::pow(p.y - g.y, 2) +
                                            std::pow(p.z - g.z, 2)));
        }
        f << scen << ',' << config << ',' << run << ',' << i << ',' << s.ues[i].label << ','
          << s.ues[i].type << ',' << p.x << ',' << p.y << ',' << p.z << ',' << dmin << '\n';
    }
}


// ---------------------------------------------------------------- diagnostic
inline void
OnUeRrcState(uint64_t imsi, uint16_t cellId, uint16_t rnti, NrUeRrc::State oldS, NrUeRrc::State newS)
{
    std::cerr << std::fixed << std::setprecision(3) << Simulator::Now().GetSeconds() << " s  IMSI "
              << imsi << " cell " << cellId << " rnti " << rnti << " : " << NrUeRrc::ToString(oldS)
              << " -> " << NrUeRrc::ToString(newS) << std::endl;
}

/** Affiche sur stderr les changements d'état RRC de tous les UE (option --traceRrc=1). */
inline void
EnableRrcTrace()
{
    Config::ConnectWithoutContext(
        "/NodeList/*/DeviceList/*/$ns3::NrUeNetDevice/NrUeRrc/StateTransition",
        MakeCallback(&OnUeRrcState));
}

/** Graine fixée comme dans la version LTE : RngSeed = 2026, RngRun = run. */
inline void
SetSeed(uint32_t run)
{
    RngSeedManager::SetSeed(2026);
    RngSeedManager::SetRun(run);
}

/** Lance la simulation avec FlowMonitor et écrit les CSV. */
inline void
RunAndWrite(Scenario& s, double simTimeS, const std::string& outDir, const std::string& sub,
            const std::string& fileStem, const std::string& scen, const std::string& config,
            uint32_t run, double rateMbps = 0, uint32_t nCranes = 0)
{
    FlowMonitorHelper fmh;
    Ptr<FlowMonitor> mon = fmh.InstallAll();
    mon->SetAttribute("DelayBinWidth", DoubleValue(0.001));
    mon->SetAttribute("JitterBinWidth", DoubleValue(0.001));
    mon->SetAttribute("PacketSizeBinWidth", DoubleValue(20));

    Simulator::Stop(Seconds(simTimeS));
    Simulator::Run();

    const std::string dir = outDir + "/" + sub;
    MakeDir(dir);
    const std::string prefix = dir + "/" + fileStem;
    Ptr<Ipv4FlowClassifier> cls = DynamicCast<Ipv4FlowClassifier>(fmh.GetClassifier());
    WriteFlowsCsv(s, mon, cls, prefix, scen, config, run, rateMbps, nCranes);
    WriteUesCsv(s, prefix, scen, config, run);
    Simulator::Destroy();
}

} // namespace portnr

#endif
