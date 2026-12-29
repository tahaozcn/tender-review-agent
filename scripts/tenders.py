"""Source material for the synthetic tenders.

Every work clause (`W`) carries the quote line that satisfies it, plus the ways a
supplier can get it wrong. `build_cases.py` combines them into quotes whose
defects are known in advance. A line is (description, qty, unit, unit price).
A plain string means the supplier answers the clause in the notes, not in the
price table.
"""

from dataclasses import dataclass, replace


@dataclass
class W:
    id: str
    text: str
    line: tuple | str
    before: str | None = "same"  # Rev A wording: "same", None (new in Rev B) or text
    short: tuple | str | None = None  # quoted below the requirement
    outdated: tuple | str | None = None  # what Rev A asked for
    alt: tuple | str | None = None  # same scope under another name
    bundle: tuple | None = None  # (host clause id, words added to the host line)
    exclusion: str | None = None  # note that takes the scope out
    # Used in the hard quotes only:
    near: tuple | str | None = None  # looks right, but one detail is below the requirement
    split: list | None = None  # correct quantity spread over two lines
    split_short: list | None = None  # two lines that add up to less than required
    undercut: str | None = None  # note that takes back part of a correct line
    inline: tuple | None = None  # the priced line itself says that part of the work is not included


@dataclass
class Info:
    """A clause that asks the supplier for nothing they must price."""

    id: str
    text: str
    before: str | None = "same"


POWER = {
    "id": "power",
    "split": "dev",
    "title": "Data Hall 2: UPS and Low-Voltage Power Distribution",
    "sections": [
        (
            "1",
            "General",
            [
                Info(
                    "1.1",
                    "The works cover the low-voltage power system of Data Hall 2 at the Employer's Tuzla campus. The hall has a design IT load of 1.2 MW.",
                ),
                Info(
                    "1.2",
                    "The Employer will provide site access, temporary power and a storage area of 150 m2 at no cost to the Contractor.",
                ),
                W(
                    "1.3",
                    "The Contractor shall provide a warranty of 36 months on all supplied equipment, starting on the date of provisional acceptance.",
                    "Warranty: 36 months from provisional acceptance.",
                    before="The Contractor shall provide a warranty of 24 months on all supplied equipment, starting on the date of provisional acceptance.",
                    outdated="Warranty: 24 months from provisional acceptance.",
                    short="Warranty: 12 months from delivery.",
                    near="Warranty: 36 months from the date of shipment.",
                ),
            ],
        ),
        (
            "2",
            "UPS system",
            [
                W(
                    "2.1",
                    "Supply and install three (3) modular online double-conversion UPS units, each rated 600 kW, in an N+1 arrangement.",
                    ("Modular online UPS, 600 kW, double conversion, supply and installation", 3, "pcs", 118000),
                    before="Supply and install three (3) modular online double-conversion UPS units, each rated 500 kW, in an N+1 arrangement.",
                    outdated=(
                        "Modular online UPS, 500 kW, double conversion, supply and installation",
                        3,
                        "pcs",
                        99000,
                    ),
                    short=("Modular online UPS, 600 kW, double conversion, supply and installation", 2, "pcs", 118000),
                    split_short=[
                        (
                            "Modular online UPS, 600 kW, double conversion, system A, supply and installation",
                            1,
                            "pc",
                            118000,
                        ),
                        (
                            "Modular online UPS, 600 kW, double conversion, system B, supply and installation",
                            1,
                            "pc",
                            118000,
                        ),
                    ],
                    split=[
                        (
                            "Modular online UPS, 600 kW, double conversion, duty units, supply and installation",
                            2,
                            "pcs",
                            118000,
                        ),
                        (
                            "Modular online UPS, 600 kW, double conversion, redundant unit, supply and installation",
                            1,
                            "pc",
                            118000,
                        ),
                    ],
                ),
                W(
                    "2.2",
                    "Each UPS shall have a lithium-ion battery system giving at least 10 minutes of autonomy at full rated load, including battery cabinets and the battery management system.",
                    ("Li-ion battery system with cabinets and BMS, 10 min autonomy at 600 kW", 3, "sets", 64000),
                    short=("Li-ion battery system with cabinets and BMS, 5 min autonomy at 600 kW", 3, "sets", 41000),
                    alt=(
                        "Energy storage for UPS: lithium racks incl. BMS, 10 minutes at rated power",
                        3,
                        "sets",
                        64500,
                    ),
                    near=("Li-ion battery system with cabinets and BMS, 10 min autonomy at 300 kW", 3, "sets", 39000),
                ),
                W(
                    "2.3",
                    "Provide one (1) external maintenance bypass panel for each UPS, so that a unit can be isolated without interrupting the load.",
                    ("External maintenance bypass panel", 3, "pcs", 7800),
                    short=("External maintenance bypass panel", 1, "pcs", 7800),
                    bundle=("2.1", "each with external wrap-around maintenance bypass panel"),
                ),
                W(
                    "2.4",
                    "Carry out a load bank test of the complete UPS system at 100% of rated load for four hours, including hire of the load banks.",
                    ("Load bank test, full rated load, 4 h, load bank hire included", 1, "lot", 14500),
                    before=None,
                    exclusion="Load banks and any load testing on site are not part of our offer.",
                    undercut="Load banks for the UPS test are to be hired by the client.",
                ),
            ],
        ),
        (
            "3",
            "Distribution",
            [
                W(
                    "3.1",
                    "Supply and install two (2) main low-voltage switchboards, 3200 A, form 4b, tested to IEC 61439.",
                    ("Main LV switchboard 3200 A, form 4b, IEC 61439", 2, "pcs", 87000),
                    short=("Main LV switchboard 2500 A, form 4b, IEC 61439", 2, "pcs", 71000),
                    alt=("MDB, 3200 A rated current, form 4b, type tested acc. to IEC 61439", 2, "pcs", 86500),
                ),
                W(
                    "3.2",
                    "Supply and install 240 m of 1600 A busbar trunking for the overhead distribution, with tap-off points every 600 mm.",
                    ("Overhead busbar trunking 1600 A, tap-off every 600 mm", 240, "m", 410),
                    before="Supply and install 180 m of 1600 A busbar trunking for the overhead distribution, with tap-off points every 600 mm.",
                    outdated=("Overhead busbar trunking 1600 A, tap-off every 600 mm", 180, "m", 410),
                    short=("Overhead busbar trunking 1600 A, tap-off every 600 mm", 200, "m", 410),
                    split=[
                        ("Overhead busbar trunking 1600 A, tap-off every 600 mm, rows A to E", 150, "m", 410),
                        ("Overhead busbar trunking 1600 A, tap-off every 600 mm, rows F to H", 90, "m", 410),
                    ],
                    split_short=[
                        ("Overhead busbar trunking 1600 A, tap-off every 600 mm, rows A to E", 150, "m", 410),
                        ("Overhead busbar trunking 1600 A, tap-off every 600 mm, rows F to H", 70, "m", 410),
                    ],
                ),
                W(
                    "3.3",
                    "Supply 96 tap-off boxes, 63 A three-phase, each with an energy meter that communicates over Modbus.",
                    ("Tap-off box 63 A 3P with Modbus energy meter", 96, "pcs", 690),
                    short=("Tap-off box 63 A 3P, without metering", 96, "pcs", 430),
                    near=("Tap-off box 63 A 3P with energy meter, pulse output", 96, "pcs", 560),
                    split=[
                        ("Tap-off box 63 A 3P with Modbus energy meter, side A", 48, "pcs", 690),
                        ("Tap-off box 63 A 3P with Modbus energy meter, side B", 48, "pcs", 690),
                    ],
                ),
                W(
                    "3.4",
                    "Supply and install an automatic transfer switch, 3200 A, between the utility supply and the generator supply.",
                    ("Automatic transfer switch utility/generator, 3200 A", 1, "pc", 32500),
                    alt=("ATS panel 3200 A, mains to genset changeover", 1, "pc", 32800),
                    bundle=(
                        "3.1",
                        "with integrated 3200 A automatic transfer switch between utility and generator incomers",
                    ),
                ),
                Info(
                    "3.5",
                    "The generator sets and their fuel system will be supplied by the Employer under a separate contract.",
                    before="Supply and install two (2) diesel generator sets of 2000 kVA, including the fuel system.",
                ),
            ],
        ),
        (
            "4",
            "Cabling, earthing and handover",
            [
                W(
                    "4.1",
                    "Supply and install all power cables between the switchboards, the UPS units and the busbar. Cables shall be halogen-free and of fire class B2ca.",
                    ("Halogen-free power cables, class B2ca, supply, laying and termination", 1, "lot", 96000),
                    short=("PVC insulated power cables, class Eca, supply, laying and termination", 1, "lot", 68000),
                    near=("Halogen-free power cables, class Cca, supply, laying and termination", 1, "lot", 84000),
                ),
                W(
                    "4.2",
                    "Provide the earthing and equipotential bonding system for Data Hall 2, including the connection to the existing earth ring.",
                    ("Earthing and equipotential bonding, connected to existing ring", 1, "lot", 11800),
                    bundle=("4.1", "incl. earthing, equipotential bonding and tie-in to the existing earth ring"),
                    exclusion="Earthing and bonding works are to be done by others.",
                ),
                W(
                    "4.3",
                    "Install surge protection devices, type 1+2, in both main switchboards.",
                    ("Surge protection device type 1+2", 2, "pcs", 1950),
                    alt=("SPD class I+II for main boards", 2, "pcs", 1900),
                    near=("Surge protection device type 2", 2, "pcs", 820),
                ),
                W(
                    "4.4",
                    "Submit a selectivity and short-circuit study for the complete installation before manufacture starts.",
                    ("Short-circuit and selectivity study", 1, "lot", 6200),
                    before=None,
                    alt=(
                        "Protection coordination report incl. fault level calculation, issued before production",
                        1,
                        "lot",
                        6000,
                    ),
                ),
                W(
                    "4.5",
                    "Train the Employer's operating staff on site for three (3) days and deliver the as-built drawings.",
                    ("On-site operator training, 3 days, and as-built drawings", 1, "lot", 4800),
                    short=("On-site operator training, 1 day, and as-built drawings", 1, "lot", 2100),
                    undercut="As-built drawings are not part of this offer.",
                ),
            ],
        ),
    ],
}

COOLING = {
    "id": "cooling",
    "split": "dev",
    "title": "Data Hall 2: Chilled Water Cooling System",
    "sections": [
        (
            "1",
            "General",
            [
                Info(
                    "1.1",
                    "The cooling system shall serve a total heat load of 1.4 MW with a chilled water supply temperature of 20 °C.",
                ),
                W(
                    "1.2",
                    "Delivery to site and complete installation shall be finished within 20 weeks of the order date.",
                    "Lead time: delivery and installation within 20 weeks of order.",
                    before="Delivery to site and complete installation shall be finished within 26 weeks of the order date.",
                    outdated="Lead time: delivery and installation within 26 weeks of order.",
                    short="Lead time: delivery and installation within 32 weeks of order.",
                    near="Lead time: delivery within 20 weeks of order; installation takes a further 9 weeks.",
                ),
                Info(
                    "1.3",
                    "Working hours on site are 08:00 to 18:00 on weekdays. Noise-producing work needs a permit from the Employer's site team.",
                ),
            ],
        ),
        (
            "2",
            "Chillers",
            [
                W(
                    "2.1",
                    "Supply and install three (3) air-cooled free-cooling chillers, each with a cooling capacity of at least 750 kW at 38 °C ambient temperature.",
                    ("Air-cooled free-cooling chiller, 750 kW at 38 °C ambient", 3, "pcs", 142000),
                    before="Supply and install three (3) air-cooled free-cooling chillers, each with a cooling capacity of at least 750 kW at 35 °C ambient temperature.",
                    outdated=("Air-cooled free-cooling chiller, 750 kW at 35 °C ambient", 3, "pcs", 131000),
                    short=("Air-cooled free-cooling chiller, 620 kW at 38 °C ambient", 3, "pcs", 119000),
                ),
                W(
                    "2.2",
                    "Chillers shall use a refrigerant with a global warming potential (GWP) below 10.",
                    "Chillers are charged with R-1234ze, GWP below 10.",
                    before=None,
                    short="Chillers are charged with R-134a, GWP 1430.",
                    bundle=("2.1", "refrigerant R-1234ze (GWP < 10)"),
                ),
                W(
                    "2.3",
                    "Provide acoustic enclosures so that the sound pressure level does not exceed 60 dB(A) at 10 m from the chillers.",
                    ("Acoustic enclosure for chiller, max. 60 dB(A) at 10 m", 3, "pcs", 16500),
                    short=("Acoustic enclosure for chiller, max. 72 dB(A) at 10 m", 3, "pcs", 9800),
                    alt=("Low-noise kit per machine: compressor and fan housing, 60 dB(A) @ 10 m", 3, "sets", 16200),
                    near=("Acoustic enclosure for chiller, max. 60 dB(A) at 20 m", 3, "pcs", 11200),
                ),
                W(
                    "2.4",
                    "Provide crane hire, lifting and positioning of the chillers on the roof steelwork.",
                    ("Crane hire, lifting and positioning on roof", 1, "lot", 13500),
                    bundle=("2.1", "delivered, craned to the roof and set on steelwork"),
                    exclusion="Cranage and lifting on site to be provided by the client.",
                ),
            ],
        ),
        (
            "3",
            "Hydraulics and room units",
            [
                W(
                    "3.1",
                    "Supply and install fourteen (14) computer room air handlers (CRAH), each with a sensible cooling capacity of 120 kW and EC fans.",
                    ("CRAH unit, 120 kW sensible, EC fans", 14, "pcs", 21500),
                    before="Supply and install twelve (12) computer room air handlers (CRAH), each with a sensible cooling capacity of 120 kW and EC fans.",
                    outdated=("CRAH unit, 120 kW sensible, EC fans", 12, "pcs", 21500),
                    short=("CRAH unit, 120 kW sensible, EC fans", 13, "pcs", 21500),
                    split=[
                        ("CRAH unit, 120 kW sensible, EC fans, north side", 8, "pcs", 21500),
                        ("CRAH unit, 120 kW sensible, EC fans, south side", 6, "pcs", 21500),
                    ],
                    split_short=[
                        ("CRAH unit, 120 kW sensible, EC fans, north side", 7, "pcs", 21500),
                        ("CRAH unit, 120 kW sensible, EC fans, south side", 6, "pcs", 21500),
                    ],
                ),
                W(
                    "3.2",
                    "Supply and install three (3) chilled water pumps with variable speed drives, two duty and one standby.",
                    ("Chilled water pump with VSD (2 duty + 1 standby)", 3, "pcs", 9400),
                    short=("Chilled water pump with VSD", 2, "pcs", 9400),
                    alt=("Circulator, inverter driven, 2+1 configuration", 3, "pcs", 9250),
                ),
                W(
                    "3.3",
                    "Provide a thermal buffer tank of 20 m3 to bridge the chiller restart time.",
                    ("Chilled water buffer tank, 20 m3", 1, "pc", 27000),
                    short=("Chilled water buffer tank, 10 m3", 1, "pc", 16500),
                    split=[
                        ("Chilled water buffer tank, 10 m3, vessel 1", 1, "pc", 14500),
                        ("Chilled water buffer tank, 10 m3, vessel 2", 1, "pc", 14500),
                    ],
                ),
                W(
                    "3.4",
                    "Supply and install all chilled water pipework in pre-insulated steel, including valves, supports and pressure testing.",
                    ("Pre-insulated steel pipework incl. valves, supports and pressure test", 1, "lot", 188000),
                    short=(
                        "Pre-insulated steel pipework incl. valves and supports, pressure test on half of the sections",
                        1,
                        "lot",
                        179000,
                    ),
                    inline=(
                        "Pre-insulated steel pipework incl. valves and supports; pressure test not included",
                        1,
                        "lot",
                        179000,
                    ),
                    undercut="Pipe supports are to be provided by the main contractor.",
                ),
                W(
                    "3.5",
                    "Install a leak detection system with sensing cable under the raised floor along all chilled water pipes.",
                    ("Leak detection system with under-floor sensing cable along CHW pipes", 1, "lot", 15400),
                    before=None,
                    alt=(
                        "Water ingress alarm: sense rope below raised floor following all pipe routes",
                        1,
                        "lot",
                        15100,
                    ),
                    exclusion="Water leak detection is outside our scope of supply.",
                ),
                Info(
                    "3.6",
                    "Make-up water treatment will be provided by the Employer's facility contractor.",
                    before="Provide a make-up water treatment plant with softener and dosing unit.",
                ),
            ],
        ),
        (
            "4",
            "Controls and handover",
            [
                W(
                    "4.1",
                    "Supply a chiller plant controller and integrate it with the existing building management system over BACnet/IP.",
                    ("Plant controller with BACnet/IP integration to existing BMS", 1, "lot", 24500),
                    short=("Plant controller, stand-alone, volt-free alarm contact only", 1, "lot", 13200),
                ),
                W(
                    "4.2",
                    "Commission the system with an integrated heat load test at 100% of the design load for 24 hours.",
                    ("Commissioning incl. 24 h integrated heat load test at 100% load", 1, "lot", 19800),
                    before="Commission the system with an integrated heat load test at 100% of the design load for 8 hours.",
                    outdated=("Commissioning incl. 8 h integrated heat load test at 100% load", 1, "lot", 12600),
                    near=("Commissioning incl. 24 h integrated heat load test at 75% load", 1, "lot", 17400),
                ),
                W(
                    "4.3",
                    "Provide preventive maintenance for the first 24 months, with at least four visits per year.",
                    ("Preventive maintenance, 24 months, 4 visits per year", 1, "lot", 22400),
                    short=("Preventive maintenance, 24 months, 2 visits per year", 1, "lot", 12800),
                    near=("Preventive maintenance, 24 months, 4 visits in total", 1, "lot", 12100),
                ),
                W(
                    "4.4",
                    "Deliver a set of critical spare parts: one compressor, two fan motors and one controller board.",
                    ("Critical spares: 1 compressor, 2 fan motors, 1 controller board", 1, "set", 17600),
                    short=("Critical spares: 2 fan motors, 1 controller board", 1, "set", 5200),
                    near=("Critical spares: 1 compressor, 1 fan motor, 1 controller board", 1, "set", 16100),
                ),
            ],
        ),
    ],
}

SECURITY = {
    "id": "security",
    "split": "test",
    "title": "Data Hall 2: Structured Cabling, Security and Fire Protection",
    "sections": [
        (
            "1",
            "General",
            [
                Info(
                    "1.1",
                    "The works cover the passive network, access control, video surveillance and fire protection of Data Hall 2 and its two meet-me rooms.",
                ),
                W(
                    "1.2",
                    "The offer shall remain valid for 90 days from the submission date.",
                    "Offer validity: 90 days from submission.",
                    before="The offer shall remain valid for 60 days from the submission date.",
                    outdated="Offer validity: 60 days from submission.",
                    short="Offer validity: 30 days from submission.",
                    near="Offer validity: 90 days from submission, except for copper cabling prices, which hold for 30 days.",
                ),
                Info(
                    "1.3", "Racks, active network equipment and servers will be supplied and installed by the Employer."
                ),
            ],
        ),
        (
            "2",
            "Structured cabling",
            [
                W(
                    "2.1",
                    "Supply and install 288 fibres of single-mode OS2 trunk cabling on each of two (2) physically separate routes between the meet-me rooms and the data hall.",
                    ("OS2 single-mode trunk, 288 fibres, per route, installed", 2, "routes", 31000),
                    before="Supply and install 144 fibres of single-mode OS2 trunk cabling on each of two (2) physically separate routes between the meet-me rooms and the data hall.",
                    outdated=("OS2 single-mode trunk, 144 fibres, per route, installed", 2, "routes", 18500),
                    short=("OS2 single-mode trunk, 288 fibres, installed", 1, "route", 31000),
                    undercut="The second trunk route is not included in the price.",
                ),
                W(
                    "2.2",
                    "Supply and install 1,920 Cat 6A shielded copper links, including patch panels and labelling.",
                    ("Cat 6A S/FTP permanent link incl. patch panel port and label", 1920, "links", 74),
                    short=("Cat 6 U/UTP permanent link incl. patch panel port and label", 1920, "links", 49),
                    alt=("Shielded class EA copper channel, terminated at panels, labelled", 1920, "links", 73),
                    split=[
                        (
                            "Cat 6A S/FTP permanent link incl. patch panel port and label, rows A to E",
                            1200,
                            "links",
                            74,
                        ),
                        ("Cat 6A S/FTP permanent link incl. patch panel port and label, rows F to H", 720, "links", 74),
                    ],
                    split_short=[
                        (
                            "Cat 6A S/FTP permanent link incl. patch panel port and label, rows A to E",
                            1200,
                            "links",
                            74,
                        ),
                        ("Cat 6A S/FTP permanent link incl. patch panel port and label, rows F to H", 620, "links", 74),
                    ],
                ),
                W(
                    "2.3",
                    "Test every fibre with an OTDR in both directions and hand over the test reports in digital form.",
                    ("Bidirectional OTDR testing of all fibres, digital reports", 1, "lot", 8900),
                    short=("OTDR testing on a 10% sample of fibres, digital reports", 1, "lot", 1900),
                    bundle=("2.1", "tested both ways by OTDR on every fibre, digital reports handed over"),
                ),
                W(
                    "2.4",
                    "Install overhead cable trays separating copper and fibre, with a total length of 420 m.",
                    ("Overhead cable tray, separate copper and fibre compartments", 420, "m", 96),
                    short=("Overhead cable tray, separate copper and fibre compartments", 350, "m", 96),
                    split=[
                        ("Overhead cable tray for copper", 210, "m", 92),
                        ("Overhead cable tray for fibre, separate run", 210, "m", 92),
                    ],
                ),
            ],
        ),
        (
            "3",
            "Access control and video",
            [
                W(
                    "3.1",
                    "Supply and install access control on eighteen (18) doors, with card readers that also verify a fingerprint or face.",
                    ("Access-controlled door set with card + biometric reader", 18, "doors", 2650),
                    before="Supply and install access control on eighteen (18) doors, with card readers.",
                    outdated=("Access-controlled door set with card reader", 18, "doors", 1580),
                    short=("Access-controlled door set with card + biometric reader", 14, "doors", 2650),
                    near=(
                        "Access-controlled door set with card reader, prepared for a biometric module",
                        18,
                        "doors",
                        1890,
                    ),
                ),
                W(
                    "3.2",
                    "Provide one (1) anti-tailgating mantrap at the entrance of the data hall.",
                    ("Mantrap with anti-tailgating detection, data hall entrance", 1, "pc", 34500),
                    before=None,
                    alt=("Interlocking security portal, single-person passage, DH2 entry", 1, "pc", 34200),
                    exclusion="Security portals and interlocking doors are excluded.",
                ),
                W(
                    "3.3",
                    "Supply and install 46 IP cameras with a resolution of at least 4 MP.",
                    ("IP dome camera, 4 MP, installed", 46, "pcs", 415),
                    before="Supply and install 38 IP cameras with a resolution of at least 4 MP.",
                    outdated=("IP dome camera, 4 MP, installed", 38, "pcs", 415),
                    short=("IP dome camera, 2 MP, installed", 46, "pcs", 265),
                    split=[
                        ("IP dome camera, 4 MP, indoor, installed", 34, "pcs", 415),
                        ("IP bullet camera, 4 MP, outdoor, installed", 12, "pcs", 440),
                    ],
                    split_short=[
                        ("IP dome camera, 4 MP, indoor, installed", 30, "pcs", 415),
                        ("IP bullet camera, 4 MP, outdoor, installed", 12, "pcs", 440),
                    ],
                ),
                W(
                    "3.4",
                    "Provide video storage for 90 days of continuous recording from all cameras.",
                    ("Network video recorder and storage, 90 days continuous, all cameras", 1, "lot", 26800),
                    short=("Network video recorder and storage, 30 days continuous, all cameras", 1, "lot", 14300),
                    alt=(
                        "VMS server with disk array sized for a 90-day retention, 24/7 recording of every channel",
                        1,
                        "lot",
                        27100,
                    ),
                    near=(
                        "Network video recorder and storage, 90 days, motion-triggered recording, all cameras",
                        1,
                        "lot",
                        17200,
                    ),
                ),
            ],
        ),
        (
            "4",
            "Fire protection",
            [
                W(
                    "4.1",
                    "Install a very early smoke detection system (aspirating type) covering the hall, the floor void and the ceiling void.",
                    ("Aspirating smoke detection: hall, floor void and ceiling void", 1, "lot", 38500),
                    short=("Aspirating smoke detection: hall only", 1, "lot", 21500),
                    alt=("VESDA-type air sampling network for room, raised floor and ceiling plenum", 1, "lot", 38900),
                    near=("Aspirating smoke detection: hall and floor void", 1, "lot", 30500),
                ),
                W(
                    "4.2",
                    "Install an inert gas extinguishing system for the data hall, including a reserve cylinder bank of the same size as the main bank.",
                    ("Inert gas extinguishing system, main + 100% reserve cylinder bank", 1, "lot", 164000),
                    short=("Inert gas extinguishing system, main cylinder bank", 1, "lot", 109000),
                    undercut="The reserve cylinder bank is quoted as an option and is not part of the total.",
                ),
                W(
                    "4.3",
                    "Carry out a room integrity (door fan) test to ISO 14520 and seal any leaks found.",
                    ("Door fan room integrity test ISO 14520 incl. sealing", 1, "lot", 5400),
                    before=None,
                    short=("Door fan room integrity test ISO 14520 incl. sealing of up to three leaks", 1, "lot", 2900),
                    inline=("Door fan room integrity test ISO 14520; sealing works charged separately", 1, "lot", 2900),
                    bundle=("4.2", "with ISO 14520 door fan test and sealing of leaks"),
                ),
                W(
                    "4.4",
                    "Connect all fire and security alarms to the Employer's monitoring platform over an open, documented protocol.",
                    ("Alarm integration to Employer's monitoring platform (Modbus TCP, documented)", 1, "lot", 9700),
                    exclusion="Interfaces to third-party monitoring software are not included.",
                ),
                Info(
                    "4.5",
                    "Portable fire extinguishers will be supplied by the Employer.",
                    before="Supply 24 portable CO2 fire extinguishers with wall brackets.",
                ),
            ],
        ),
    ],
}

FITOUT = {
    "id": "fitout",
    "split": "test",
    "title": "Data Hall 2: Architectural Fit-Out",
    "sections": [
        (
            "1",
            "General",
            [
                Info("1.1", "The fit-out covers the white space of Data Hall 2 and the staging room next to it."),
                W(
                    "1.2",
                    "The Contractor shall provide a performance bond of 10% of the contract value, valid until provisional acceptance.",
                    "Performance bond: 10% of the contract value, valid until provisional acceptance.",
                    before="The Contractor shall provide a performance bond of 5% of the contract value, valid until provisional acceptance.",
                    outdated="Performance bond: 5% of the contract value, valid until provisional acceptance.",
                    near="Performance bond: 10% of the contract value, valid for 60 days from the order date.",
                ),
            ],
        ),
        (
            "2",
            "Raised floor",
            [
                W(
                    "2.1",
                    "Supply and install 620 m2 of raised floor, 800 mm high, with a uniform load capacity of 20 kN/m2.",
                    ("Raised floor, 800 mm, 20 kN/m2, installed", 620, "m2", 138),
                    before="Supply and install 560 m2 of raised floor, 800 mm high, with a uniform load capacity of 20 kN/m2.",
                    outdated=("Raised floor, 800 mm, 20 kN/m2, installed", 560, "m2", 138),
                    near=("Raised floor, 800 mm, 12 kN/m2, installed", 620, "m2", 104),
                    split=[
                        ("Raised floor, 800 mm, 20 kN/m2, white space, installed", 480, "m2", 138),
                        ("Raised floor, 800 mm, 20 kN/m2, staging room, installed", 140, "m2", 138),
                    ],
                    split_short=[
                        ("Raised floor, 800 mm, 20 kN/m2, white space, installed", 480, "m2", 138),
                        ("Raised floor, 800 mm, 20 kN/m2, staging room, installed", 100, "m2", 138),
                    ],
                ),
                W(
                    "2.2",
                    "Provide one (1) equipment ramp with handrails at the entrance of the staging room.",
                    ("Equipment ramp with handrails, staging room", 1, "pc", 5200),
                    bundle=("2.1", "including equipment ramp with handrails at the staging room"),
                    exclusion="Ramps and handrails are excluded.",
                ),
                W(
                    "2.3",
                    "Supply 140 perforated floor tiles with adjustable dampers.",
                    ("Perforated floor tile with adjustable damper", 140, "pcs", 118),
                    short=("Perforated floor tile without damper", 140, "pcs", 71),
                    split_short=[
                        ("Perforated floor tile with adjustable damper, white space", 90, "pcs", 118),
                        ("Perforated floor tile with adjustable damper, spare", 30, "pcs", 118),
                    ],
                ),
            ],
        ),
        (
            "3",
            "Aisle containment",
            [
                W(
                    "3.1",
                    "Supply and install hot aisle containment for eight (8) aisles, with self-closing doors at both ends of each aisle.",
                    ("Hot aisle containment, self-closing doors at both ends", 8, "aisles", 14800),
                    before="Supply and install hot aisle containment for six (6) aisles, with self-closing doors at both ends of each aisle.",
                    outdated=("Hot aisle containment, self-closing doors at both ends", 6, "aisles", 14800),
                    near=(
                        "Hot aisle containment, self-closing door at one end, fixed panel at the other",
                        8,
                        "aisles",
                        12100,
                    ),
                    alt=(
                        "HAC enclosure per corridor: roof panels, two auto-closing door sets (front and rear)",
                        8,
                        "sets",
                        14900,
                    ),
                ),
                W(
                    "3.2",
                    "Supply 1,500 blanking panels, 1U, tool-free mounting.",
                    ("Blanking panel 1U, tool-free", 1500, "pcs", 2.4),
                    short=("Blanking panel 1U, tool-free", 1000, "pcs", 2.4),
                ),
            ],
        ),
        (
            "4",
            "Doors, lighting and finishes",
            [
                W(
                    "4.1",
                    "Supply and install four (4) double-leaf steel doors with fire rating EI 90.",
                    ("Double-leaf steel door EI 90, installed", 4, "pcs", 3900),
                    near=("Double-leaf steel door EI 60, installed", 4, "pcs", 3100),
                ),
                W(
                    "4.2",
                    "Install LED lighting at 500 lux, with emergency lighting that runs for three (3) hours on battery.",
                    ("LED lighting 500 lux incl. emergency lighting, 3 h battery", 1, "lot", 42500),
                    near=("LED lighting 500 lux incl. emergency lighting, 1 h battery", 1, "lot", 37800),
                    undercut="Emergency lighting is not part of our offer.",
                ),
                W(
                    "4.3",
                    "Seal the concrete slab under the raised floor with a dust-binding epoxy coating.",
                    ("Dust-binding epoxy coating of slab below raised floor", 1, "lot", 13600),
                    alt=(
                        "Two-component resin sealer on concrete under access floor, prevents dusting",
                        1,
                        "lot",
                        13900,
                    ),
                    exclusion="Coating or sealing of concrete surfaces is excluded.",
                ),
                W(
                    "4.4",
                    "Clean the finished hall to ISO 14644-1 class 8 and hand over a particle measurement report.",
                    ("Final cleaning to ISO 14644-1 class 8 incl. particle report", 1, "lot", 7400),
                    before=None,
                    undercut="Particle measurements are to be arranged by the client.",
                ),
                Info(
                    "4.5",
                    "Signage and floor markings will be done by the Employer.",
                    before="Supply and install signage and floor markings.",
                ),
            ],
        ),
    ],
}


def merge(tender_id, title, first, second):
    """Join two tenders into one long tender. The second one's sections are renumbered."""
    offset = len(first["sections"])

    def moved(clause_id):
        section, number = clause_id.split(".")
        return f"{int(section) + offset}.{number}"

    sections = list(first["sections"])
    for number, name, clauses in second["sections"]:
        shifted = [
            replace(c, id=moved(c.id), bundle=(moved(c.bundle[0]), c.bundle[1]))
            if isinstance(c, W) and c.bundle
            else replace(c, id=moved(c.id))
            for c in clauses
        ]
        sections.append((str(int(number) + offset), name, shifted))
    return {"id": tender_id, "split": first["split"], "title": title, "sections": sections}


MEP = merge("mep", "Data Hall 2: Combined Power and Cooling Package", POWER, COOLING)
INTERIOR = merge("interior", "Data Hall 2: Combined Security and Fit-Out Package", SECURITY, FITOUT)

# Cases: planted defects per quote. `traps` are correct offers worded to look wrong.
# `math` breaks a line total or the grand total; plain code must catch it.
CASES = [
    ("power-01", POWER, {}, {"2.3": "bundle", "3.1": "alt"}, None),
    ("power-02", POWER, {"2.1": "outdated", "3.2": "outdated", "1.3": "outdated"}, {"4.3": "alt"}, None),
    ("power-03", POWER, {"2.4": "missing", "4.4": "missing"}, {"3.4": "bundle"}, None),
    ("power-04", POWER, {"2.2": "short", "3.3": "short", "4.1": "short"}, {"3.4": "bundle"}, "line"),
    ("power-05", POWER, {"2.4": "excluded", "4.2": "excluded", "4.5": "short"}, {"2.2": "alt"}, None),
    ("power-06", POWER, {"3.4": "missing", "2.3": "short", "1.3": "short", "3.1": "short"}, {"4.4": "alt"}, None),
    ("cooling-01", COOLING, {}, {"2.4": "bundle", "3.5": "alt", "2.3": "alt"}, "total"),
    ("cooling-02", COOLING, {"3.1": "outdated", "2.1": "outdated", "4.2": "outdated"}, {"3.2": "alt"}, None),
    ("cooling-03", COOLING, {"3.5": "excluded", "2.4": "excluded", "4.4": "short"}, {"2.2": "bundle"}, None),
    ("cooling-04", COOLING, {"2.2": "missing", "3.3": "missing"}, {"2.4": "bundle"}, None),
    ("cooling-05", COOLING, {"2.3": "short", "3.4": "short", "4.1": "short", "1.2": "short"}, {"3.5": "alt"}, None),
    (
        "cooling-06",
        COOLING,
        {"3.1": "short", "2.2": "short", "4.3": "short", "3.2": "missing"},
        {"2.4": "bundle"},
        "line",
    ),
    ("security-01", SECURITY, {}, {"2.3": "bundle", "3.2": "alt", "4.1": "alt"}, None),
    (
        "security-02",
        SECURITY,
        {"2.1": "outdated", "3.1": "outdated", "3.3": "outdated", "1.2": "outdated"},
        {"4.3": "bundle"},
        None,
    ),
    ("security-03", SECURITY, {"3.2": "missing", "4.3": "missing"}, {"3.4": "alt"}, None),
    ("security-04", SECURITY, {"3.2": "excluded", "4.4": "excluded"}, {"2.2": "alt"}, "total"),
    ("security-05", SECURITY, {"2.2": "short", "2.3": "short", "4.2": "short"}, {"4.1": "alt"}, None),
    (
        "security-06",
        SECURITY,
        {"3.1": "short", "3.3": "short", "4.1": "short", "2.4": "short"},
        {"2.3": "bundle"},
        None,
    ),
    (
        "security-07",
        SECURITY,
        {"3.4": "short", "4.3": "short", "2.1": "short", "2.4": "missing"},
        {"3.2": "alt"},
        "line",
    ),
    ("security-08", SECURITY, {}, {"2.2": "alt", "3.4": "alt", "4.3": "bundle"}, None),
]
# The hard quotes answer tenders twice as long.
HARD_CASES = [
    (
        "mep-01",
        MEP,
        {
            "1.3": "near",
            "2.1": "split_short",
            "2.4": "undercut",
            "4.1": "near",
            "5.2": "near",
            "7.1": "split_short",
            "8.3": "near",
        },
        {"3.2": "split", "7.3": "split", "4.4": "alt"},
        None,
    ),
    (
        "mep-02",
        MEP,
        {"2.2": "near", "3.2": "split_short", "4.5": "undercut", "6.3": "near", "7.4": "undercut", "8.2": "near"},
        {"2.1": "split", "7.1": "split", "3.4": "bundle", "6.4": "bundle"},
        "line",
    ),
    (
        "mep-03",
        MEP,
        {"3.3": "near", "4.3": "near", "8.4": "near", "7.4": "inline", "7.5": "missing", "3.2": "outdated"},
        {"2.1": "split", "7.3": "split", "4.2": "bundle", "6.2": "bundle"},
        None,
    ),
    (
        "mep-04",
        MEP,
        {},
        {
            "2.1": "split",
            "3.2": "split",
            "3.3": "split",
            "7.1": "split",
            "7.3": "split",
            "4.2": "bundle",
            "6.4": "bundle",
            "7.5": "alt",
        },
        None,
    ),
    (
        "mep-05",
        MEP,
        {
            "6.1": "outdated",
            "7.1": "outdated",
            "1.3": "near",
            "2.4": "excluded",
            "4.5": "undercut",
            "8.3": "near",
            "4.3": "near",
        },
        {"3.3": "split", "3.4": "alt", "7.2": "alt"},
        "total",
    ),
    (
        "mep-06",
        MEP,
        {
            "4.4": "missing",
            "6.2": "missing",
            "2.2": "near",
            "6.3": "near",
            "7.4": "undercut",
            "8.2": "near",
            "5.2": "near",
        },
        {"3.2": "split", "2.3": "bundle", "7.1": "split"},
        None,
    ),
    (
        "interior-01",
        INTERIOR,
        {
            "1.2": "near",
            "2.2": "split_short",
            "3.1": "near",
            "4.2": "undercut",
            "5.2": "near",
            "6.1": "split_short",
            "8.2": "near",
        },
        {"2.4": "split", "3.3": "split", "7.1": "alt"},
        None,
    ),
    (
        "interior-02",
        INTERIOR,
        {"2.1": "undercut", "3.3": "split_short", "3.4": "near", "7.1": "near", "8.1": "near", "8.4": "undercut"},
        {"2.2": "split", "6.1": "split", "4.3": "bundle"},
        "line",
    ),
    (
        "interior-03",
        INTERIOR,
        {
            "4.1": "near",
            "4.3": "inline",
            "6.1": "near",
            "6.3": "split_short",
            "8.3": "missing",
            "3.3": "outdated",
            "8.2": "undercut",
        },
        {"2.4": "split", "2.3": "bundle", "3.2": "alt"},
        None,
    ),
    (
        "interior-04",
        INTERIOR,
        {},
        {
            "2.2": "split",
            "2.4": "split",
            "3.3": "split",
            "6.1": "split",
            "7.1": "alt",
            "8.3": "alt",
            "4.3": "bundle",
            "3.4": "alt",
        },
        None,
    ),
    (
        "interior-05",
        INTERIOR,
        {
            "5.2": "outdated",
            "7.1": "outdated",
            "3.1": "near",
            "4.4": "excluded",
            "6.2": "excluded",
            "8.1": "near",
            "4.2": "undercut",
        },
        {"2.2": "split", "4.1": "alt", "8.3": "alt"},
        "total",
    ),
    (
        "interior-06",
        INTERIOR,
        {
            "8.4": "missing",
            "4.3": "missing",
            "1.2": "near",
            "2.2": "split_short",
            "3.4": "near",
            "6.3": "split_short",
            "8.2": "near",
        },
        {"3.3": "split", "6.2": "bundle", "2.3": "bundle"},
        None,
    ),
]

# What each planted defect should be called in a review.
DEFECT_TYPE = {"near": "short", "split_short": "short", "undercut": "excluded", "inline": "excluded"}

# Added to every hard quote. None of it touches a clause, so none of it is a finding.
EXTRA_LINES = [
    ("Project management and documentation", 1, "lot", 12000),
    ("Option, not in scope of tender: remote monitoring subscription, 12 months", 1, "lot", 3600),
]
EXTRA_NOTES = [
    "Meals and accommodation for the client's staff are not included.",
    "Import duties outside Türkiye are not included.",
]

SUPPLIERS = ["Karaca Endustri", "Nordwind Systems", "Altin Kule Teknik", "Marmara Proses", "Delta Saha"]
