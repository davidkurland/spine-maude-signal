"""Term-to-category maps for MAUDE device-problem and patient-problem terms.

Each report is counted once per category if it carries at least one listed term. Device-problem terms in
NONINFORMATIVE_DEV carry no usable information about how the device failed and are left out of the tables.
Device-problem and patient-problem terms not listed in any category are also left out.
"""

DEV = {
 "Fracture / breakage": ["Break", "Fracture", "Crack", "Implant breakage or physical damage", "Component(s), broken",
                         "Material Fragmentation"],
 "Migration / dislodgement": ["Migration or Expulsion of Device", "Migration", "Device Slipped", "Device Dislodged or Dislocated",
                              "Unintended Movement", "Dislodged", "Displacement", "Expulsion", "Component Falling"],
 "Loosening / failure to integrate": ["Loosening of Implant Not Related to Bone-Ingrowth", "Loose", "Loose or Intermittent Connection",
                                      "Failure to Osseointegrate", "Osseointegration Problem", "Unstable", "Failure To Adhere Or Bond"],
 "Disassembly / detachment": ["Detachment Of Device Component", "Detachment of Device or Device Component", "Disassembly",
                              "Disconnection", "Disengaged", "Material Separation", "Connection Problem", "Component Missing"],
 "Deformation / collapse": ["Material Deformation", "Material Twisted/Bent", "Bent", "Collapse", "Mechanics Altered",
                            "Material Protrusion/Extrusion", "Material Integrity Problem"],
 "Wear / corrosion / debris": ["Metal Shedding Debris", "Corroded", "Naturally Worn", "Biocompatibility",
                               "Device Appears to Trigger Rejection", "Torn Material", "Material Split, Cut or Torn"],
 "Malposition / insertion difficulty": ["Malposition of Device", "Failure to Align", "Difficult to Insert", "Positioning Problem",
                                        "Difficult To Position", "Failure to Advance", "Difficult to Advance", "Mechanical Jam",
                                        "Sticking", "Physical Resistance/Sticking", "Entrapment of Device",
                                        "Improper or Incorrect Procedure or Method", "Use of Device Problem", "Fitting Problem",
                                        "Inadequacy of Device Shape and/or Size", "Device Damaged by Another Device",
                                        "Human-Device Interface Problem", "Device Handling Problem"],
 "Difficult to remove / retained fragment": ["Difficult to Remove", "Device, or device fragments remain in patient"],
 "Incompatibility / wrong component": ["Device-Device Incompatibility", "Patient-Device Incompatibility", "Compatibility Problem",
                                       "Patient Device Interaction Problem", "Nonstandard Device"],
}
NONINFORMATIVE_DEV = {"Adverse Event Without Identified Device or Use Problem", "No Apparent Adverse Event",
                      "Insufficient Device Problem Information", "Appropriate Device Problem Term/Code Not Available",
                      "Unknown (for use when the device problem is not known)", "Other (for use when an appropriate device code cannot be identified)",
                      "Device Issue", "Mechanical Problem", "Device Operates Differently Than Expected",
                      "Explanted", "Replace", "Device remains implanted", "Implant, removal of", "Implant, repositioning of",
                      "Device, removal of (non-implant)"}

PAT = {
 "Pain": ["Pain", "Neck Pain", "Implant Pain", "Discomfort", "Inadequate Pain Relief"],
 "Infection": ["Unspecified Infection", "Post Operative Wound Infection"],
 "Nonunion / impaired healing": ["Nonunion/Delayed-union Bone Fracture", "Impaired Healing", "Inadequate Osseointegration"],
 "Bone fracture / vertebral injury": ["Bone Fracture(s)", "Spinal Column Injury"],
 "Neurological deficit": ["Numbness", "Nerve Damage", "Neurological Deficit/Dysfunction", "Spinal Cord Injury", "Paralysis",
                          "Weakness", "Neuropathy", "Muscle Weakness/Atrophy", "Unspecified Nervous System Problem"],
 "Dysphagia": ["Dysphagia/ Odynophagia"],
 "CSF leak": ["Cerebrospinal Fluid Leakage"],
 "Osteolysis": ["Osteolysis"],
 "Heterotopic ossification": ["Extraskeletal ossification"],
 "Hypersensitivity / inflammation": ["Hypersensitivity/Allergic reaction", "Reaction", "Inflammation"],
 "Bleeding / hematoma": ["Hematoma", "Hemorrhage/Blood Loss/Bleeding"],
 "Stenosis / loss of motion": ["Stenosis", "Loss of Range of Motion"],
 "Death": ["Death"],
}
