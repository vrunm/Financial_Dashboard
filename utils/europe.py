"""DAX and FTSE 100 members as {name: Yahoo Finance symbol}.

Taken from the Wikipedia index pages on 22 December 2026. Membership changes a few times a year, so update the
lists from those pages when it does. The SEC-based pages do not cover these listings.
They appear on price pages only.
"""

DAX = {
    "Adidas": "ADS.DE", "Airbus": "AIR.PA", "Allianz": "ALV.DE", "BASF": "BAS.DE", "Bayer": "BAYN.DE",
    "Beiersdorf": "BEI.DE", "BMW": "BMW.DE", "Brenntag": "BNR.DE", "Commerzbank": "CBK.DE", "Continental": "CON.DE",
    "Daimler Truck": "DTG.DE", "Deutsche Bank": "DBK.DE", "Deutsche Börse": "DB1.DE", "Deutsche Post": "DHL.DE",
    "Deutsche Telekom": "DTE.DE", "E.ON": "EOAN.DE", "Fresenius": "FRE.DE", "Fresenius Medical Care": "FME.DE",
    "GEA Group": "G1A.DE", "Hannover Re": "HNR1.DE", "Heidelberg Materials": "HEI.DE", "Henkel": "HEN3.DE",
    "Infineon Technologies": "IFX.DE", "Mercedes-Benz Group": "MBG.DE", "Merck": "MRK.DE",
    "MTU Aero Engines": "MTX.DE", "Munich Re": "MUV2.DE", "Porsche SE": "PAH3.DE", "Qiagen": "QIA.DE",
    "Rheinmetall": "RHM.DE", "RWE": "RWE.DE", "SAP": "SAP.DE", "Scout24": "G24.DE", "Siemens": "SIE.DE",
    "Siemens Energy": "ENR.DE", "Siemens Healthineers": "SHL.DE", "Symrise": "SY1.DE",
    "Volkswagen Group": "VOW3.DE", "Vonovia": "VNA.DE", "Zalando": "ZAL.DE",
}

FTSE_100 = {
    "3i": "III.L", "Aberdeen Group": "ABDN.L", "Admiral Group": "ADM.L", "Airtel Africa": "AAF.L",
    "Airtel Mobile Commerce": "AMC.L", "Alliance Witan": "ALW.L", "Anglo American plc": "AAL.L",
    "Antofagasta plc": "ANTO.L", "Associated British Foods": "ABF.L", "AstraZeneca": "AZN.L",
    "Autotrader Group": "AUTO.L", "Aviva": "AV.L", "Babcock International": "BAB.L", "BAE Systems": "BA.L",
    "Balfour Beatty": "BBY.L", "Barclays": "BARC.L", "Barratt Redrow": "BTRW.L", "BP": "BP.L",
    "British American Tobacco": "BATS.L", "British Land": "BLND.L", "BT Group": "BT-A.L", "Bunzl": "BNZL.L",
    "Burberry Group": "BRBY.L", "Centrica": "CNA.L", "Coca-Cola Europacific Partners": "CCEP.L",
    "Coca-Cola HBC": "CCH.L", "Compass Group": "CPG.L", "Computacenter": "CCC.L", "Convatec": "CTEC.L",
    "Croda International": "CRDA.L", "DCC Energy": "DCC.L", "Diageo": "DGE.L", "Diploma": "DPLM.L",
    "EasyJet": "EZJ.L", "Endeavour Mining": "EDV.L", "Experian": "EXPN.L", "F & C Investment Trust": "FCIT.L",
    "Fresnillo plc": "FRES.L", "Games Workshop": "GAW.L", "Glencore": "GLEN.L", "GSK plc": "GSK.L",
    "Haleon": "HLN.L", "Halma plc": "HLMA.L", "Hiscox": "HSX.L", "Howdens Joinery": "HWDN.L", "HSBC": "HSBA.L",
    "ICG": "ICG.L", "IHG Hotels & Resorts": "IHG.L", "IMI": "IMI.L", "Imperial Brands": "IMB.L", "Informa": "INF.L",
    "International Airlines Group": "IAG.L", "Intertek": "ITRK.L", "Investec": "INVP.L", "Ithaca Energy": "ITH.L",
    "JD Sports": "JD.L", "Lion Finance Group": "BGEO.L", "Kingfisher plc": "KGF.L", "Land Securities": "LAND.L",
    "Legal & General": "LGEN.L", "Lloyds Banking Group": "LLOY.L", "LondonMetric Property": "LMP.L",
    "London Stock Exchange Group": "LSEG.L", "M&G": "MNG.L", "Marks & Spencer": "MKS.L",
    "Melrose Industries": "MRO.L", "Metlen Energy & Metals": "MTLN.L", "National Grid plc": "NG.L",
    "NatWest Group": "NWG.L", "Next plc": "NXT.L", "Pearson plc": "PSON.L", "Pershing Square Holdings": "PSH.L",
    "Polar Capital Technology Trust": "PCT.L", "Prudential plc": "PRU.L", "Reckitt": "RKT.L", "RELX": "REL.L",
    "Rentokil Initial": "RTO.L", "Rio Tinto": "RIO.L", "Rolls-Royce Holdings": "RR.L", "Sage Group": "SGE.L",
    "Sainsbury's": "SBRY.L", "Scottish Mortgage Investment Trust": "SMT.L", "Segro": "SGRO.L",
    "Severn Trent": "SVT.L", "Shell plc": "SHEL.L", "Smiths Group": "SMIN.L", "Smith & Nephew": "SN.L",
    "Spirax Group": "SPX.L", "SSE plc": "SSE.L", "Standard Chartered": "STAN.L", "Standard Life": "SDLF.L",
    "St. James's Place": "STJ.L", "Tesco": "TSCO.L", "Tritax Big Box REIT": "BBOX.L", "Unilever": "ULVR.L",
    "United Utilities": "UU.L", "Vodafone Group": "VOD.L", "Weir": "WEIR.L", "Whitbread": "WTB.L", "WPP": "WPP.L",
}

# London shares are quoted in pence, apart from these.
NOT_PENCE = {"CPG.L": "USD", "IHG.L": "USD", "MTLN.L": "EUR"}

# Yahoo's older data for some of these switches between units (up to 100x jumps), so history starts after that.
# London symbols start in 2000 unless listed here.
HISTORY_START = {"PCT.L": "2013-01-03", "BGEO.L": "2012-02-28", "DB1.DE": "2001-06-01"}


def history_start(ticker):
    """First date of usable price history, or None to keep everything."""
    return HISTORY_START.get(ticker, "2000-01-01" if ticker.endswith(".L") else None)


def currency(ticker):
    """Quote currency of a built-in or European symbol. None when it is not known."""
    if ticker.endswith(".L"):
        return NOT_PENCE.get(ticker, "pence") if ticker in FTSE_100.values() else None
    if ticker in DAX.values():
        return "EUR"
    return "USD" if "." not in ticker and "^" not in ticker and "=" not in ticker else None
