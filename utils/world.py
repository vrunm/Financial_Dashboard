"""Companies and quote currencies outside the US, as {name: Yahoo Finance symbol}.

DAX, FTSE 100, Straits Times Index and KOSPI 200 members, taken from the Wikipedia index pages on 22 December
2026. Membership changes a few times a year, so update the lists from those pages when it does. The SEC-based
pages do not cover these listings, so they appear on the price pages and the Strategy lab only.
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

STI = {
    "CapitaLand Ascendas REIT": "A17U.SI", "CapitaLand Integrated Commercial Trust": "C38U.SI",
    "CapitaLand Investment": "9CI.SI", "City Developments Limited": "C09.SI", "DBS Group Holdings": "D05.SI",
    "DFI Retail Group Holdings Limited": "D01.SI", "Frasers Centrepoint Trust": "J69U.SI",
    "Frasers Logistics & Commercial Trust": "BUOU.SI", "Genting Singapore PLC": "G13.SI",
    "Hongkong Land Holdings": "H78.SI", "Jardine Matheson Holdings Limited": "J36.SI",
    "Keppel Corporation": "BN4.SI", "Keppel DC Reit": "AJBU.SI", "Mapletree Industrial Trust": "ME8U.SI",
    "Mapletree Logistics Trust": "M44U.SI", "Mapletree Pan Asia Commercial Trust": "N2IU.SI", "OCBC Bank": "O39.SI",
    "SATS": "S58.SI", "Seatrium Limited": "5E2.SI", "Sembcorp Industries": "U96.SI", "Singapore Airlines": "C6L.SI",
    "Singapore Exchange": "S68.SI", "Singtel": "Z74.SI", "Singapore Technologies Engineering": "S63.SI",
    "Thai Beverages": "Y92.SI", "United Overseas Bank": "U11.SI", "UOL Group": "U14.SI",
    "Venture Corporation": "V03.SI", "Wilmar International": "F34.SI",
    "Yangzijiang Shipbuilding Holdings": "BS6.SI",
}

KOSPI_200 = {
    "Amorepacific": "090430.KS", "Amorepacific Holdings": "002790.KS", "APR": "278470.KS",
    "Sama Aluminium": "006110.KS", "BGF Retail": "282330.KS", "BNK Financial": "138930.KS",
    "Celltrion": "068270.KS", "Cheil Worldwide": "030000.KS", "Chong Kun Dang": "185750.KS", "CJ": "001040.KS",
    "CJ CheilJedang": "097950.KS", "CJ Logistics": "000120.KS", "Cosmax": "192820.KS",
    "Hankook Shell Oil": "002960.KS", "Coway": "021240.KS", "CS Wind": "112610.KS", "d'Alba Global": "483650.KS",
    "Doosan Fuel Cell": "336260.KS", "Daewoo E&C": "047040.KS", "Daewoong": "003090.KS",
    "Daewoong Pharmaceutical": "069620.KS", "DB HiTek": "000990.KS", "DB Insurance": "005830.KS", "DL": "000210.KS",
    "DL E&C": "375500.KS", "DN Automotive": "007340.KS", "Dongsuh": "026960.KS", "Dongwon Industries": "006040.KS",
    "Dongwon Systems": "014820.KS", "Doosan": "000150.KS", "Doosan Bobcat": "241560.KS",
    "Doosan Enerbility": "034020.KS", "Doosan Robotics": "454910.KS", "DoubleU Games": "192080.KS",
    "Ecopro Materials": "450080.KS", "Emart": "139480.KS", "F&F": "383220.KS", "Foosung": "093370.KS",
    "Green Cross": "006280.KS", "GS": "078930.KS", "GS Retail": "007070.KS", "Hana Financial": "086790.KS",
    "Hanall Biopharma": "009420.KS", "Hanil Cement": "300720.KS", "Hanjin KAL": "180640.KS", "Hankook": "161390.KS",
    "Hankook & Company": "000240.KS", "Hanmi Pharm": "128940.KS", "Hanmi Science": "008930.KS",
    "Hanmi Semiconductor": "042700.KS", "Hanon Systems": "018880.KS", "Hansol Chemical": "014680.KS",
    "PI Advanced Materials": "178920.KS", "Hanwha": "000880.KS", "Hanwha Aerospace": "012450.KS",
    "Hanwha Engine": "082740.KS", "Hanwha Life": "088350.KS", "Hanwha Ocean": "042660.KS",
    "Hanwha Solutions": "009830.KS", "Hanwha Systems": "272210.KS", "HD Construction Equipment": "267270.KS",
    "HD Hyundai": "267250.KS", "HD Hyundai Electric": "267260.KS", "HD Hyundai Heavy Industries": "329180.KS",
    "HD Hyundai Marine Engine": "071970.KS", "HD Hyundai Marine Solution": "443060.KS", "HD KSOE": "009540.KS",
    "Hankuk Carbon": "017960.KS", "HiteJinro": "000080.KS", "HL Mando": "204320.KS", "HMM": "011200.KS",
    "Hotel Shilla": "008770.KS", "HS Hyosung Advanced Materials": "298050.KS", "Hybe": "352820.KS",
    "Hyosung Heavy Industries": "298040.KS", "Hyosung TNC": "298020.KS", "Hyundai AutoEver": "307950.KS",
    "Hyundai Department Store": "069960.KS", "Hyundai E&C": "000720.KS", "Hyundai Elevator": "017800.KS",
    "Hyundai Glovis": "086280.KS", "Hyundai Marine & Fire": "001450.KS", "Hyundai Mobis": "012330.KS",
    "Hyundai Motor": "005380.KS", "Hyundai Rotem": "064350.KS", "Hyundai Steel": "004020.KS",
    "Hyundai WIA": "011210.KS", "IM Financial": "139130.KS", "Industrial Bank of Korea": "024110.KS",
    "Isu Petasys": "007660.KS", "Isu Specialty Chemical": "457190.KS", "JB Financial": "175330.KS",
    "Kakao": "035720.KS", "KakaoBank": "323410.KS", "KakaoPay": "377300.KS", "Kangwon Land": "035250.KS",
    "KB Financial": "105560.KS", "KCC": "002380.KS", "KEPCO": "015760.KS", "KEPCO E&C": "052690.KS",
    "KEPCO KPS": "051600.KS", "Kia": "000270.KS", "Kiwoom Securities": "039490.KS", "Kolmar Korea": "161890.KS",
    "Kolon Industries": "120110.KS", "Korea Aerospace": "047810.KS", "Gaon Cable": "000500.KS",
    "Korea Gas": "036460.KS", "Korea Investment": "071050.KS", "SK Networks": "001740.KS",
    "Korea Zinc": "010130.KS", "Korean Air": "003490.KS", "Krafton": "259960.KS", "KT": "030200.KS",
    "KT&G": "033780.KS", "Kumho Petrochemical": "011780.KS", "Kumho Tire": "073240.KS", "L&F": "066970.KS",
    "LG": "003550.KS", "LG Chem": "051910.KS", "LG CNS": "064400.KS", "LG Display": "034220.KS",
    "LG Electronics": "066570.KS", "LG Energy Solution": "373220.KS", "LG H&H": "051900.KS",
    "LG Innotek": "011070.KS", "LG Uplus": "032640.KS", "LIG Nex1": "079550.KS", "Lotte": "004990.KS",
    "Lotte Chemical": "011170.KS", "Lotte Chilsung": "005300.KS", "Lotte Fine Chemical": "004000.KS",
    "Lotte Shopping": "023530.KS", "Lotte Wellfood": "280360.KS", "LS": "006260.KS", "LS Electric": "010120.KS",
    "Meritz Financial": "138040.KS", "Mirae Asset Securities": "006800.KS", "Misto": "081660.KS",
    "Miwon Commercial": "002840.KS", "Miwon Specialty Chemical": "268280.KS", "Naver": "035420.KS",
    "NC": "036570.KS", "Netmarble": "251270.KS", "NH Investment & Securities": "005940.KS", "Nongshim": "004370.KS",
    "Iljin Electric": "103590.KS", "OCI Holdings": "010060.KS", "Orion": "271560.KS", "Orion Holdings": "001800.KS",
    "Ottogi": "007310.KS", "Pan Ocean": "028670.KS", "Paradise": "034230.KS", "Poongsan": "103140.KS",
    "POSCO": "005490.KS", "POSCO DX": "022100.KS", "POSCO Future M": "003670.KS",
    "POSCO International": "047050.KS", "S-1": "012750.KS", "Sanil Electric": "062040.KS",
    "Samsung Biologics": "207940.KS", "Samsung C&T": "028260.KS", "Samsung Card": "029780.KS",
    "Samsung E&A": "028050.KS", "Samsung Electro-Mechanics": "009150.KS", "Samsung Electronics": "005930.KS",
    "Samsung Epis": "0126Z0.KS", "Samsung Fire & Marine": "000810.KS", "Samsung Heavy Industries": "010140.KS",
    "Samsung Life": "032830.KS", "Samsung SDI": "006400.KS", "Samsung SDS": "018260.KS",
    "Samsung Securities": "016360.KS", "Samyang Foods": "003230.KS", "SD Biosensor": "137310.KS",
    "Seah Besteel": "001430.KS", "Seah Steel Holdings": "003030.KS", "Shinhan Financial": "055550.KS",
    "Shinsegae": "004170.KS", "SK": "034730.KS", "SK Biopharm": "326030.KS", "SK Bioscience": "302440.KS",
    "SK Chemicals": "285130.KS", "SK Hynix": "000660.KS", "Daeduck Electronics": "353200.KS",
    "SK Innovation": "096770.KS", "SK Square": "402340.KS", "SK Telecom": "017670.KS", "SKC": "011790.KS",
    "SL": "005850.KS", "S-Oil": "010950.KS", "Taekwang Industrial": "003240.KS",
    "Taihan Cable & Solution": "001440.KS", "Hyosung Corp": "004800.KS", "Woori Financial": "316140.KS",
    "Seoul Guarantee Insurance": "031210.KS", "Hyundai GF Holdings": "005440.KS", "Youngone": "111770.KS",
    "Youngone Holdings": "009970.KS", "Yuhan": "000100.KS",
}

# Label shown in the company picker -> symbol.
COMPANIES_ABROAD = {f"{name} ({index})": ticker
                    for index, members in (("DAX", DAX), ("FTSE 100", FTSE_100), ("STI", STI), ("KOSPI 200", KOSPI_200))
                    for name, ticker in members.items()}

# Singapore shares are quoted in Singapore dollars, apart from these.
NOT_SGD = {"D01.SI": "USD", "H78.SI": "USD", "J36.SI": "USD"}

# London shares are quoted in pence, apart from these.
NOT_PENCE = {"CPG.L": "USD", "IHG.L": "USD", "MTLN.L": "EUR"}

# Yahoo's older data for some of these has unit errors, negative prices or large unexplained jumps, so history
# starts after the last one.
# London symbols start in 2000 unless listed here.
HISTORY_START = {
    "PCT.L": "2013-01-03", "BGEO.L": "2012-02-28", "DB1.DE": "2007-06-11", "FRE.DE": "2001-06-11",
    "S58.SI": "2000-05-12", "Y92.SI": "2023-02-03",
    "000080.KS": "2009-10-19", "000240.KS": "2012-10-04", "000660.KS": "2002-12-27", "001040.KS": "2007-09-28",
    "001440.KS": "2007-03-07", "001740.KS": "2004-12-21", "003030.KS": "2018-10-05", "004990.KS": "2002-10-01",
    "032640.KS": "2008-01-15", "071970.KS": "2017-05-25", "457190.KS": "2024-05-02",
    "000120.KS": "2007-09-11", "006110.KS": "2000-10-17", "035420.KS": "2013-07-30",
}


def history_start(ticker):
    """First date of usable price history, or None to keep everything."""
    return HISTORY_START.get(ticker, "2000-01-01" if ticker.endswith(".L") else None)


def currency(ticker):
    """Quote currency of a built-in or European symbol. None when it is not known."""
    if ticker.endswith(".L"):
        return NOT_PENCE.get(ticker, "pence") if ticker in FTSE_100.values() else None
    if ticker in DAX.values():
        return "EUR"
    if ticker.endswith(".SI"):
        return NOT_SGD.get(ticker, "SGD") if ticker in STI.values() else None
    if ticker.endswith(".KS"):
        return "KRW" if ticker in KOSPI_200.values() else None
    return "USD" if "." not in ticker and "^" not in ticker and "=" not in ticker else None
