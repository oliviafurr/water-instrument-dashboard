"""
Shared data, constants, and helper functions for the Water Instrument Dashboard.
All item content is drawn from water_instrument_v11_alternate_conceptions_bank.docx.

Color tokens live in theme.py. Import them from there in any new code:
    from theme import CC_COLOR, AC_COLOR, AC_FADED_COLOR, FLAG_COLOR

Each user's data file can live as either a local path (for dev) or a OneDrive
share URL (for deployed apps). data_path is detected as a URL when it starts
with http(s); the file is downloaded via OneDrive's public shares API.
"""

import base64
import http.cookiejar
import io
import os
import re
import urllib.parse
import urllib.request

import pandas as pd
import numpy as np

# Re-export color tokens so older imports (`from data import CC_COLOR`) keep working.
# theme.py is the single source of truth for the palette.
from theme import CC_COLOR, AC_COLOR, AC_FADED_COLOR, FLAG_COLOR  # noqa: F401

# ── Anchoring Concept definitions ────────────────────────────────────────────
# The decorative emoji icons were removed in the dark-theme refactor.
# If you need a visual marker per AC, use a colored dot in the page CSS.
ANCHORING_CONCEPTS = {
    "AC1: Atoms": {
        "items": [1],
        "description": "Matter consists of atoms that have internal structures that dictate their chemical and physical behavior",
    },
    "AC2: Bonding": {
        "items": [2, 3, 4, 5, 6],
        "description": "Atoms interact via electrostatic forces to form chemical bonds",
    },
    "AC3: Structure & Function": {
        "items": [7, 8, 9, 10, 11],
        "description": "Chemical compounds have geometric structures that influence their chemical and physical behaviors",
    },
    "AC4: Intermolecular Forces": {
        "items": [12, 13, 14, 15, 16, 17, 18, 19, 21],
        "description": " Intermolecular forces (electrostatic forces between molecules) dictate the physical behavior of matter",
    },
    "AC5: Reactions": {
        "items": [22, 23],
        "description": "Matter changes, forming products that have new chemical and physical properties",
    },
    "AC6: Energy & Thermodynamics": {
        "items": [20, 24, 25, 26, 31, 32],
        "description": "Energy is the key currency of chemical reactions in molecular-scale systems as well as macroscopic systems",
    },
    "AC7: Kinetics": {
        "items": [28, 29, 30],
        "description": "Chemical changes have a time scale over which they occur",
    },
    "AC8: Equilibrium": {
        "items": [27, 33, 34, 35, 36, 37, 38],
        "description": "All physical and chemical changes are, in principle, reversible and often reach a state of dynamic equilibrium",
    },
}
# Which Anchoring Concepts were assessed at each time point.
# Names must match the keys of ANCHORING_CONCEPTS exactly.
TIME_POINTS = {
    "Assessment Time Point 1": ["AC1: Atoms", "AC2: Bonding", "AC3: Structure & Function", "AC5: Reactions"],
    "Assessment Time Point 2": ["AC4: Intermolecular Forces"],
    "Assessment Time Point 3": ["AC6: Energy and Thermodynamics", "AC7: Kinetics"],
    "Assessment Time Point 4": ["AC8: Equilibrium"],
}

# ── Item bank: question text, correct conception, alternate conceptions ────────
# Drawn directly from the alternate conceptions bank document
ITEMS = {
    1: {
        "text": "D₂O is comprised of one of hydrogen's isotopes deuterium (²H) and oxygen. How do D₂O and H₂O compare?",
        "correct_choice": "D₂O has a higher mass than H₂O.",
        "correct_conception": "This choice reflects the correct idea that isotopes of the same element have different masses due to different numbers of neutrons; deuterium has a greater mass than hydrogen because of this.",
        "alternate_conceptions": [
            "Isotopes of the same element have the same number of protons but differ in their number of neutrons. Consider how changes in the numbers of protons, neutrons, and electrons can influence an atom's identity, mass, and charge.",
            "Isotopes of the same element have the same number of protons but differ in their number of neutrons. Consider how changes in numbers of protons, neutrons, and electrons can influence an atom's identity, mass, charge, and radius.",
            "Isotopes of the same element have the same number of protons but differ in their number of neutrons. Consider how changes in the numbers of protons, neutrons, and electrons can influence an atom's identity, mass, and charge.",
        ],
        "vocab_note": "You may be confusing 'isotope' with 'ion'. Isotopes differ only in neutron count (not proton or electron count).",
    },
    2: {
        "text": "Which of the following best describes the electrons in a bond formed between H and O in a water molecule?",
        "correct_choice": "Core electrons do not participate, and valence electrons are shared in a polar covalent bond.",
        "correct_conception": "This choice reflects the correct idea that valence electrons are shared in covalent bonding, core electrons do not participate, and that the bond between H and O is polar.",
        "alternate_conceptions": [
            "While this choice correctly identifies that the bond between H and O is polar, it also reflects the idea that core and valence electrons are shared in a covalent bond. It is true that valence electrons are share in covalent bonds, but why are core electrons not shared?",
            "This choice reflects the idea that core and valence electrons are shared in a covalent bond. It is true that valence electrons are share in covalent bonds, but why are core electrons not shared? Additionally, this bond between H and O would be a polar bond. Think about what factors must be considered to determine bond polarity.",
            "While this choice correctly identifies that only valence electrons are shared in a covalent bond and that core electrons do not participate, it also reflects the idea that the bond between O and H is nonpolar. Review the electronegativities of H and O. Would this difference result in a polar or nonpolar bond?",
        ],
        "vocab_note": "The terms 'core' vs. 'valence' electrons are critical here. They cannot be used interchangeably.",
    },
    3: {
        "text": "How does ionic bonding (e.g. NaCl) differ from the bond formed between H and O in a water molecule?",
        "correct_choice": "Ionic bonding occurs when positive and negative ions are held together by electrostatic forces. ",
        "correct_conception": "This choice reflects the correct idea that positive and negative ions are held together by electrostatic forces in an ionic bond",
        "alternate_conceptions": [
            "This choice reflects the idea that ionic bonding involves the sharing of electrons. Electron sharing only occurs in covalent bonding. Remember that ionic bonding involves ions. What ions would be involved in a compound such as NaCl?",
            "Electron transfer can explain how ions form, but ionic bonding involves the electrostatic attractions between oppositely charged ions. How is the formation of ions different from the interactions that hold an ionic compound together?",
            "Ionic bonding involves the electrostatic attractions between oppositely charged ions.  This choice reflects the commonly seen trend that ionic bonding occurs between a metal and a nonmetal. Consider the underlying chemistry that may be contributing to this trend.",
        ],
        "vocab_note": "It is rather common to confuse 'transfer' with 'sharing'. Distinguishing ionic vs. covalent at the electron level is key.",
    },
    4: {
        "text": "What causes the attraction in a bond between H and O in a single water molecule?",
        "correct_choice": "The valence electrons of each atom are attracted to the nucleus of the other atom.",
        "correct_conception": "This choice correctly recognizes that covalent bonding between H and O in a water molecule occurs when valence electrons of each atom are attracted to the nucleus of the other atom.",
        "alternate_conceptions": [
            "This choice reflects the idea that the bond between H and O is ionic. In reality this bond is covalent. Consider the similarities and differences between covalent and ionic bonds as well as between partial charges of molecules and charged ions.",
            "This choice reflects the idea that a bond between H and O will form because oxygen needs to fulfill its octet. Remember that we must consider both atoms involved when thinking about bonding.",
            "This choice relies on the electronegativity difference between O and H as an explanation for the bonds in a water molecule. Consider what properties of atoms and molecules contribute to electronegativity and its implications.",
        ],
        "vocab_note": "Electronegativity language like 'attracts the electron to itself' can reinforce a misconception that the electron fully transfers.",
    },
    5: {
        "text": "Which location on the potential energy diagram represents the highest likelihood of two O atoms existing as a molecule?",
        "correct_choice": "B, the energy minimum on the potential energy diagram",
        "correct_conception": "This choice correctly identifies that a bond between two O atoms in an oxygen molecule is most likely to exist at the energy minimum on the potential energy curve, represented by point B in the diagram.",
        "alternate_conceptions": [
            "This choice reflects the idea that a bond between two O atoms in an oxygen molecule is associated with the highest potential energy. Remember that the bond between two O atoms is quite stable. Which point on this potential energy diagram indicates energetic stability?",
            "This choice reflects the idea that a bond between two O atoms in an oxygen molecule is associated with zero potential energy and a large internuclear distance. Consider the implications of what it means to have zero potential energy and the nature of bond lengths.",
        ],
        "vocab_note": "Stability and low energy are commonly conflated concepts. Consider what stability means in the context of a covalent bond.",
    },
    6: {
        "text": "How would you compare the attractive and repulsive forces of the two O atoms in an O₂ molecule at the lowest potential energy (B)?",
        "correct_choice": "There are net repulsive forces at A, net attractive forces at B, and zero net forces at C.",
        "correct_conception": "This choice correctly recognizes that this potential energy curve shows net repulsive forces at A, net attractive forces a B, and zero net forces at C.",
        "alternate_conceptions": [
            "This choice identifies that there are net attractive forces at B. Consider what the implications of having net attractive forces between two O atoms.",
            "Look closely at the horizontal dotted line on the graph. Consider which point is closest to zero. What do positive and negative values of potential energy mean at the atomic scale?",
            "This choice identifies that there are zero net forces at C. Based on the reasoning used in Q5, consider what points on this curve represent net attractive forces and net repulsive forces.",
            "This choice identifies that there are net repulsive forces at A. Based on the reasoning used in Q5, consider what points on this curve represent net attractive forces and net repulsive forces.",
        ],
        "vocab_note": None,
    },
    7: {
        "text": "What factors in the Lewis Structure help determine the molecular shape of a water molecule?",
        "correct_choice": "Both the bonds and lone pairs, since they exert repulsive forces.",
        "correct_conception": "This choice correctly recognizes that the molecular shape of water is determined by both bonds and lone pairs.",
        "alternate_conceptions": [
            "While this choice correctly identifies that lone pairs play a role in determining the molecular shape of water, it is missing the role of the bonds. Consider how the bonds and lone pairs in a water molecule each contribute to its bent molecular shape.",
            "While this choice correctly identifies that bonds play a role in determining the molecular shape of water, it is missing the role of lone pairs. Consider how the bonds and lone pairs in a water molecule each contribute to its bent molecular shape.",
        ],
        "vocab_note": "Students using VSEPR rules sometimes over-index on lone pairs as 'dominant.'",
    },
    8: {
        "text": "Which bonding model most accurately explains the shape of H₂O?",
        "correct_choice": "The sp³ hybridized bonding model",
        "correct_conception": "This choice correctly identifies that the sp³ hybridized bonding model most accurately explains the shape of a water molecule.",
        "alternate_conceptions": [
            "This choice reflects the idea that the shape of water is best explained by a bonding model that is not fully hybridized. Remember that orbital hybridization influences molecular structure. What orbital hybridization does a water molecule exhibit?",
            "This choice reflects the idea that the shape of water is best explained by a fully unhybridized bonding model. Recall that many molecules have hybridized orbitals. What orbital hybridization does a water molecule exhibit?",
            "This choice reflects the idea that the shape of water is best explained by a fully unhybridized bonding model. Additionally, it reflects an inaccurate bonding structure of water. Consider the role that orbital hybridization plays in molecular structure. What orbital hybridization does a water molecule exhibit?",
        ],
        "vocab_note": "Instructors who de-emphasize hybridization in GC (saving it for organic) may see high rates of the 'molecular geometry' alternate conception. This is pedagogically intentional for some courses.",
    },
    9: {
        "text": "Which representation best depicts a water molecule's electron density distribution (high electron density shaded in red)?",
        "correct_choice": "High electron density around the O atom in H₂O due to electronegativity",
        "correct_conception": "This choice correctly recognizes the high electron density around the O atom in H2O due to electronegativity difference between H and O.",
        "alternate_conceptions": [
            "This choice identifies that water is a polar molecular with distinct areas of higher and lower electron density. There will be high electron density around the O atom in H2O due to O being more electronegative than H. Think about how the structure of H2O influences its polarization.",
            "There will be high electron density around the O atom in H2O because O is very electronegative and H is less electronegative. Consider what the electron density maps like the ones shown above can tell us about a molecule’s polarity.",
        ],
        "vocab_note": None,
    },
    10: {
        "text": "What determines the distribution of electron density in a water molecule?",
        "correct_choice": "All of the electrons (core and valence) will be more localized around the oxygen atom because the nucleus of oxygen has a strong pull on the electrons.",
        "correct_conception": "This choice correctly recognizes that the high electron density around the O atom in H2O is due to electronegativity.",
        "alternate_conceptions": [
            "While this choice identifies that electrons will be more localized around the oxygen atom, it is not due to charges. Consider the difference between partial charges on a molecule and charged ionic species. What role does electronegativity play in determining electron density distribution?",
            "This choice makes a distinction between core and valence electrons. While there are distinct differences between the roles of core and valence electrons, these differences do not contribute to the distribution of electron density in a molecule. Consider what electronegativity means on the molecular scale and how this influences electron density.",
            "This choice is likely reflective of the Heisenberg uncertainty principal. This principle states that it is impossible to simultaneously know both the exact position and momentum of an electron, however, we can determine areas of electron density in a molecule based on atomic characteristics. Specifically consider the role electronegativity may play.",
        ],
        "vocab_note": "Distinguishing 'charge' from 'electronegativity' is critical; students often conflate these.",
    },
    11: {
        "text": "What is the relationship between the partial charges, shape, and the polarity of H₂O?",
        "correct_choice": "Shape and partial charges determine polarity of the molecule.",
        "correct_conception": "This choice correctly recognizes that both shape and partial charges determine polarity of the molecule.",
        "alternate_conceptions": [
            "While this choice recognizes that partial charges play a role in determining the polarity of a molecule, it leaves out the role of shape. Consider how a shape and partial charges each contribute to the polarity of a molecule.",
            "While this choice recognizes the connection between partial changes, shape and polarity of a molecule, there is a directionality piece that needs to be further developed. The choice recognizes that partial charges contribute to polarity, however, shape partial charges do not contribute to molecular shape. Consider how partial charges and shape may each inform polarity.",
            "While this choice recognizes the connection between partial changes, shape and polarity of a molecule, there is a directionality piece that needs to be further developed. Consider the roles that shape and partial charges contribute in determining the polarity of a molecule.",
        ],
        "vocab_note": None,
    },
    12: {
        "text": "Which best describes intermolecular forces in an aqueous solution?",
        "correct_choice": "They are a result of uneven distributions of electrons in a molecule.",
        "correct_conception": "This choice correctly reasons that IMFs occur in an aqueous solution when there is an uneven distribution of electrons in molecules.",
        "alternate_conceptions": [
            "While this choice recognizes that some IMFs only occur between polar molecules, it does not recognize the other types of IMFs that occur in an aqueous solution. Consider London dispersion forces and hydrogen bonding IMFs. What types of molecules can participate in these IMFs?",
            "This choice reflects the idea that only occur between different kinds of molecules. Consider the fact that IMFs are present in pure water. What characteristics of water molecules may contribute to the occurrence of these IMFs?",
            "Intermolecular forces are between molecules while intramolecular forces between atoms within a single molecule. The slight difference in these words is important to recognize.",
        ],
        "vocab_note": "Students often frame IMFs as exclusively between 'different' molecules and may forget self-interactions (e.g., water-water hydrogen bonding).",
    },
    13: {
        "text": "Identify which atoms are involved in intermolecular forces with the two water molecules and describe their interaction.",
        "correct_choice": "There are hydrogen bonds between atoms 2 and 4.",
        "correct_conception": "This choice correctly recognizes that hydrogen bonding occurs between a hydrogen and an intermolecular electrophilic heteroatom, which in this case is the O.",
        "alternate_conceptions": [
            "While this choice recognizes that hydrogen bonding requires an intermolecular electrophilic heteroatom, consider (based on the name) what other atom hydrogen bonding must involve.",
            "Recall that, despite the name, hydrogen bonding is an intermolecular force, meaning that it involves more than one atom. Hydrogen bonding will occur between the H of one water molecule and the O of another.",
            "While this choice recognizes that hydrogen bonding is intermolecular and requires a hydrogen atom, consider, based on electrophilicity, what intermolecular atom H would be attracted to.",
        ],
        "vocab_note": "Numbering ambiguity in diagrams can contribute to errors here; clarity in atom labeling helps.",
    },
    14: {
        "text": "How do London Dispersion Forces occur in water?",
        "correct_choice": "An instantaneous uneven distribution of electrons induces instantaneous dipoles in neighboring molecules.",
        "correct_conception": "This choice correctly recognizes that LDFs are instantaneous dipoles that induce other instantaneous dipoles.",
        "alternate_conceptions": [
            "LDFs involve instantaneous dipoles rather than permanent dipoles. What types of IMFs involve permanent dipoles?",
            "LDFs involve instantaneous dipoles rather than permanent dipoles. What types of IMFs involve permanent dipoles?",
            "LDFs involve instantaneous dipoles rather than permanent dipoles. What types of IMFs involve permanent dipoles?",
        ],
        "vocab_note": "The word 'induces' is key and often glossed over; substituting 'attracts' or 'causes' is not appropriate here.",
    },
    15: {
        "text": "Why do London Dispersion Forces occur in water?",
        "correct_choice": "Fluctuation of one electron cloud can cause fluctuations in a nearby electron cloud, so that they attract to each other.",
        "correct_conception": "This choice correctly identifies that LDFs are due to sequential fluctuations in electron clouds.",
        "alternate_conceptions": [
            "This choice reflects that idea that LDFs are due to charges rather than sequential fluctuations in electron clouds. Consider the difference between full and partial charges on a molecule.",
            "This choice recognizes that LDFs are due to fluctuations in electron clouds of molecules, however, consider what may cause a fluctuation in an electron cloud. Could fluctuation of one electron cloud cause fluctuation of a neighboring electron cloud?",
            "While it is true that like charges typically repel each other, LDFs do not require repulsion to be overcome before the IMF can form. Consider what may be caused by a fluctuation in an electron cloud.",
        ],
        "vocab_note": "The sequential vs. simultaneous distinction is subtle. The language like 'cause' vs. 'happen at the same time' matters here.",
    },
    16: {
        "text": "What is inside the bubbles in a pot of boiling water?",
        "correct_choice": "The bubbles contain water (water vapor).",
        "correct_conception": "This choice correctly identifies that the bubbles from boiling water contain gaseous water. Boiling is physical change meaning that no bonds are broken when water boils.",
        "alternate_conceptions": [
            "This choice recognizes that the substance inside the bubbles is gaseous. Consider what molecules would be making up this gaseous matter.",
            "Recall that boiling is a physical change and not a chemical change. This means that no bonds are broken when a substance boils. What types of forces are being overcome during boiling?",
            "Recall that boiling is a physical change and not a chemical change. This means that no bonds are broken when a substance boils. What types of forces are being overcome during boiling?",
        ],
        "vocab_note": "This item probes a well-documented alternate conception. The word 'boiling' triggers the idea of decomposition for many students.",
    },
    17: {
        "text": "Which of the following best describes the phase change of water boiling at 100°C?",
        "correct_choice": "H₂O molecules gain energy resulting in a phase change to gas, and temperature remains constant.",
        "correct_conception": "This choice correctly identifies that temperature remains constant during a phase change.",
        "alternate_conceptions": [
            "This choice recognizes that temperature will continue to rise before the boiling point. However, at the boiling point, temperature will remain constant during the phase change. Think about what the energy input is contributing to during the phase change.",
            "This choice recognizes that after phase change, temperature will continue to increase. However, at boiling point, temperature will remain constant during the phase change. Think about what the energy input is contributing to during the phase change.",
        ],
        "vocab_note": "Heating curve diagrams are frequently used in chemistry. Although the line plateas at certain times in the heating curve, this does not mean that nothing is happening.",
    },
    18: {
        "text": "Which molecular-level properties can explain why less energy is required to melt H₂O(s) than vaporize H₂O(l)?",
        "correct_choice": "Liquid water has a dynamic molecular network whereas solid water has a rigid crystal structure.",
        "correct_conception": "This choice reflects a correct understanding of hydrogen bonding differences in solid vs. liquid water.",
        "alternate_conceptions": [
            "This choice reflects the assumption that the kinetic properties of a bulk amount of water are the same the kinetic properties of individual water molecules, however, they are different. Think about examples of other properties that are different for bulk substance vs individual molecules.",
            "While the language of this choice is true, this is not the most scientifically accurate response to the question. Consider what role the hydrogen bonding network of water may play in the energy difference.",
            "This choice attributes the energy difference to vapor pressure. You are on the right track thinking about IMFs. Consider what role the hydrogen bonding network of water may play in the energy difference.",
        ],
        "vocab_note": None,
    },
    19: {
        "text": "If you could compare two individual water molecules, what would be different between an individual molecule of H₂O in the gas phase and an individual molecule in the solid phase?",
        "correct_choice": "The gas phase H₂O molecule is the same as the solid phase H₂O molecule.",
        "correct_conception": "This choice reflects a correct understanding of the immutability of molecular-level water properties.",
        "alternate_conceptions": [
            "This choice reflects the assumption that bulk density properties apply to individual molecules. However, density is a bulk property, so an individual molecule is the same at each phase.",
            "This choice reflects the assumption that bulk temperature properties apply to individual molecules. However, temperature is a bulk property, so an individual molecule is the same at each phase.",
            "Recall that phase change is a physical change rather than a chemical change, so nothing will change about the bonds as a result of phase change. Consider the differences between chemical and physical changes as well as between intermolecular and intramolecular forces.",
        ],
        "vocab_note": "This item targets the macro-micro distinction. Be careful not to apply bulk properties to the molecular scale.",
    },
    20: {
        "text": "What do you expect to happen to a kinetic energy distribution curve with an increase in temperature?",
        "correct_choice": "The maximum would shift right, and the curve will get wider because there is a larger variance in the speed of the molecules.",
        "correct_conception": "This choice correctly recognizes that at higher temperatures there is a larger variance in molecular speed.",
        "alternate_conceptions": [
            "Increasing temperature does not change the overall number of molecules. Instead, increasing temperature results in a larger variance in molecular speed. What changes would that cause to the shape of the distribution curve?",
            "Increasing temperature does not change the area under the curve. Instead, increasing temperature results in a larger variance in molecular speed. How would the shape of the curve change to reflect this without altering the mathematical area under the curve?",
            "This choice recognizes that the maximum of the curve would shift right, however, the temperature increase will also result in a larger variance in molecular speed. What changes would that cause to the shape of the distribution curve?",
        ],
        "vocab_note": "Students often focus on the shift of the peak without recognizing the broadening of the curve.",
    },
    21: {
        "text": "Why is energy input required for phase changes A and B on a heating curve for water?",
        "correct_choice": "The energy input in A and B overcomes intermolecular forces to change phases.",
        "correct_conception": "This choice correctly recognizes that phase change occurs due to energy input overcoming intermolecular forces.",
        "alternate_conceptions": [
            "Energy input is required for a phase change to occur. This increase the overall energy of the system, but this energy is specifically to overcome intermolecular forces. Consider why this would result in certain areas of the curve being flat and others being sloped.",
            "While phase change inherently takes time, phase changes are not time dependent. Consider what the required energy input could be used to overcome.",
            "Recall that phase change is a physical change rather than a chemical change, so nothing will change about the bonds as a result of phase change. Consider what forces must be overcome for a phase change to occur.",
        ],
        "vocab_note": "Students frequently confuse breaking IMFs with breaking intramolecular bonds. Vocabulary around 'bonds' is ambiguous in common usage.",
    },
    22: {
        "text": "Select the diagram that best describes the formation of water from its constituent elements.",
        "correct_choice": "Water molecules form from the reaction of diatomic elemental oxygen and hydrogen molecules (H₂ + O₂ → H₂O)",
        "correct_conception": "This choice correctly identifies the diagram representing water molecules forming from the reaction of diatomic elemental oxygen and hydrogen molecules.",
        "alternate_conceptions": [
            "Recall that some elements exist naturally as diatomic elements. Since this is true for elemental oxygen and hydrogen, what ratio of reactants would be needed to form water?",
            "Recall that hydrogen and oxygen each exist naturally as diatomic molecules. Additionally, take note that OH is a negatively charged species. Consider what ratio of reactants would be needed to form water from diatomic elemental oxygen and hydrogen molecules.",
            "This choice recognizes that hydrogen exists naturally as a diatomic element. Recall that this is true for oxygen as well. Consider what ratio of reactants would be needed to form water from diatomic elemental oxygen and hydrogen molecules.",
        ],
        "vocab_note": "Remember that elemental O and H exist as diatomic molecules.",
    },
    23: {
        "text": "Why does the formation of water release energy?",
        "correct_choice": "Because the energy required to break bonds in reactants is less than the energy released by forming bonds in water.",
        "correct_conception": "This choice correctly recognizes that energy is required to break bonds and released when bonds are formed.",
        "alternate_conceptions": [
            "The idea that energy is released by breaking bonds is a common alternate conception. When stable bonds form, such as those in water molecules, this actually releases energy and therefore energy input is required to break bonds.",
            "This choice recognizes that energy is required to break bonds, however, energy is actually released when bonds form. Think about characteristics of bonds and molecules that support this being true.",
            "This choice recognizes that energy is released when bonds form, however, energy is actually required to break bonds. Think about characteristics of bonds and molecules that support this being true.",
        ],
        "vocab_note": "The directionality of energy in bond breaking vs. forming is a foundational and persistent alternate conception.",
    },
    24: {
        "text": "Which option best describes the entropy change of the reaction shown?",
        "correct_choice": "The change in entropy is negative because entropy is determined by the number of ways to distribute energy in the system.",
        "correct_conception": "This choice correctly identifies that the change in entropy is negative for this reaction because entropy is determined by the number of ways to distribute energy.",
        "alternate_conceptions": [
            "The change in entropy is negative for this reaction. Entropy is determined by the number of ways to distribute energy. Based on this definition, why would the change in entropy be negative for this reaction?",
            "This choice identifies that the change in entropy is negative, however, this is not due to randomness. There are fewer ways to distribute energy in the products than in the reactants.",
            "This choice recognizes that entropy is determined by the number of ways to distribute energy. However, because there are fewer ways to distribute energy in the products than in the reactants, the change in entropy would be negative.",
        ],
        "vocab_note": "Instructors who introduce entropy as 'disorder' or 'randomness' may see elevated alternate conceptions here. The microstate/energy distribution framing aligns better with the correct answer.",
    },
    25: {
        "text": "Given that the reaction below is exothermic, and the change in entropy is negative, which best describes the spontaneity of the reaction?",
        "correct_choice": "It will be spontaneous at low temperatures.",
        "correct_conception": "This choice correctly recognizes that when entropy is negative and a reaction is exothermic, the reaction will be spontaneous only at low temperatures.",
        "alternate_conceptions": [
            "While this choice identifies that an exothermic reaction with negative entropy will be spontaneous, this is only true at low temperatures. What value(s) would need to change for the reaction to be spontaneous at all temperature?",
            "While this choice identifies that an exothermic reaction with negative entropy will be spontaneous, this is only true at low temperatures. What value(s) would need to change for the reaction to be spontaneous at high temperature?",
            "When entropy is negative and a reaction is exothermic, the reaction will be spontaneous at all temperatures. What value(s) would need to change for the reaction to be nonspontaneous?",
        ],
        "vocab_note": "Students may know the Gibbs equation but struggle to apply it to sign analysis across temperature ranges.",
    },
    26: {
        "text": "Select the free energy curve that best describes the formation of water: 2H₂(g) + O₂(g) ⇌ 2H₂O(l), Keq = 2.4 × 10⁴⁷ @ 500 K",
        "correct_choice": "Formation of water is spontaneous (ΔG < 0); correct application of free energy curve",
        "correct_conception": "This choice correctly recognizes that the formation of water is spontaneous (∆G < 0) and matches this with the appropriate curve.",
        "alternate_conceptions": [
            "The formation of water is spontaneous, so ∆G < 0. How would this alter the shape of the curve?",
            "The formation of water is spontaneous, so ∆G < 0. How would this alter the shape of the curve?",
        ],
        "vocab_note": None,
    },
    27: {
        "text": "What does an equilibrium constant (Keq) with a value of 2.4 × 10⁴⁷ at 500 K tell you about the reaction: 2H₂(g) + O₂(g) ⇌ 2H₂O(l)?",
        "correct_choice": "There will be primarily water at equilibrium.",
        "correct_conception": "This choice correctly identifies that higher Keq values correspond to primarily products at equilibrium.",
        "alternate_conceptions": [
            "This choice recognizes that the given value of Keq is large, however this does not give us information about the speed of the reaction. What type of values could give us information about the rate?",
            "This choice recognizes that the given value of Keq is large, however, this would correspond to primarily products at equilibrium. Think about the mathematical relationship that Keq represents.",
            "At equilibrium, the rates of forward and reverse reactions are equal, however this does not mean that the amounts of products and reactants are equivalent at equilibrium. Think about the mathematical relationship that Keq represents.",
        ],
        "vocab_note": "Students often confuse the magnitude of Keq with the rate of reaching equilibrium.",
    },
    28: {
        "text": "Which best describes the rate of an exothermic and endothermic reaction occurring at the same temperature?",
        "correct_choice": "The rate of reaction cannot be determined from the provided information.",
        "correct_conception": "This choice correctly recognizes that reaction rates cannot be determined based on enthalpy.",
        "alternate_conceptions": [
            "Recall that thermodynamic quantities and kinetic quantities give us different information about a reaction. What kinetic information would be needed to determine the rates of each of these reactions?",
            "Recall that thermodynamic quantities and kinetic quantities give us different information about a reaction. What kinetic information would be needed to determine the rates of each of these reactions?",
            "Recall that thermodynamic quantities and kinetic quantities give us different information about a reaction. What kinetic information would be needed to determine the rates of each of these reactions?",
        ],
        "vocab_note": "The conflation of thermodynamics with kinetics is a foundational and widespread alternate conception.",
    },
    29: {
        "text": "Which of the following is directly related to the reaction rate and why? 2H₂(g) + O₂(g) ⇌ 2H₂O(l)",
        "correct_choice": "Thermodynamic quantities do not provide information about reaction times.",
        "correct_conception": "This choice correctly identifies that reaction rate is independent of thermodynamic properties.",
        "alternate_conceptions": [
            "Enthalpy is a thermodynamic property. Recall that thermodynamic quantities and kinetic quantities give us different information about a reaction. What information could enthalpy give us about this reaction?",
            "Entropy is a thermodynamic property. Recall that thermodynamic quantities and kinetic quantities give us different information about a reaction. What information could entropy give us about this reaction?",
            "Gibbs free energy is a thermodynamic property. Recall that thermodynamic quantities and kinetic quantities give us different information about a reaction. What information could Gibbs free energy give us about the reaction?",
        ],
        "vocab_note": "This item directly probes the thermo-kinetics conflation; all three alternate conceptions are common.",
    },
    30: {
        "text": "The reaction 2H₂(g) + O₂(g) → 2H₂O(l) is a 2nd order reaction with respect to O₂(g). What does the reaction order tell you?",
        "correct_choice": "The extent to which the concentration of O₂ affects the reaction rate.",
        "correct_conception": "This choice correctly identifies that reaction order describes effects of concentration on rate.",
        "alternate_conceptions": [
            "The given reaction order describes the effects of concentration on rate. What property or value would give you information about the change in concentration of reactants or products over time?",
            "The given reaction order describes the effects of concentration on rate rather than a proportion. Think about why this reaction is second order with respect to O₂.",
            "Reaction order and stoichiometric values are not directly related. The reaction order describes the effects of concentration on rate. Consider how this is different than the stoichiometric ratio.",
        ],
        "vocab_note": None,
    },
    31: {
        "text": "Based on the first law of thermodynamics (ΔU = q + w), what do you expect to happen when the valve between H₂(g) and O₂(g) bulbs is opened?",
        "correct_choice": "What will happen cannot be determined based on the first law of thermodynamics.",
        "correct_conception": "This choice reflects a correct understanding of when and how to use or not use the first law of thermodynamics.",
        "alternate_conceptions": [
            "Mixing is an example of a physical change. The first law of thermodynamics explains how the internal energy of a system changes in response to heat or work. Why is that not helpful in determining what will happen when the valve is opened?",
            "The first law of thermodynamics explains how the internal energy of a system changes in response to heat or work. Why is that not helpful in determining what will happen when the valve is opened?",
            "The first law of thermodynamics explains how the internal energy of a system changes in response to heat or work. Why is that not helpful in determining what will happen when the valve is opened?",
        ],
        "vocab_note": "Students may try to apply ΔH or ΔG reasoning rather than recognizing the limits of the first law.",
    },
    32: {
        "text": "How is the mixing of H₂(g) and O₂(g) related to the 2nd law of thermodynamics?",
        "correct_choice": "The gases will mix and increase the number of ways energy can be distributed, so entropy will increase.",
        "correct_conception": "This choice reflects a correct application of the second law of thermodynamics.",
        "alternate_conceptions": [
            "This choice recognizes that entropy will increase once the valve is opened, however this is not directly correlated to the increase in volume. The increase in entropy is because of the increase in the number of ways to distribute energy when the gases mix.",
            "This choice recognizes that entropy will increase once the valve is opened, however this is not because of the formation of water. The increase in entropy is because of the increase in the number of ways to distribute energy when the gases mix. What information would be needed to determine if water will form?",
            "Once the valve is opened and the gases mix, the entropy of the system will increase. This is not due to pressure, but rather due to an increase in the number of ways to distribute energy. What would cause the entropy to decrease?",
        ],
        "vocab_note": "Volume and entropy are often equated by students; distinguishing microstates from volume is important.",
    },
    33: {
        "text": "When the reaction quotient (Q) is equivalent to the equilibrium constant (Keq) for: 2H₂(g) + O₂(g) ⇌ 2H₂O(l), what conclusions can you draw?",
        "correct_choice": "The reaction is at equilibrium.",
        "correct_conception": "This choice correctly recognizes that Q = Keq at equilibrium.",
        "alternate_conceptions": [
            "When Q < Keq there are primarily reactants present. However, when Q = Keq the reaction is at equilibrium. Consider what information equilibrium gives us about the forward and reverse reactions.",
            "When Q > Keq there are primarily products present. However, when Q = Keq the reaction is at equilibrium. Consider what information equilibrium gives us about the forward and reverse reactions.",
            "When Q = Keq the reaction is at equilibrium. At equilibrium, the rates of forward and reverse reactions are equal, however this does not mean that the amounts of products and reactants are equivalent at equilibrium. Think about the mathematical relationships that Q and Keq represent.",
        ],
        "vocab_note": None,
    },
    34: {
        "text": "Based on Kw, what must always be true about an acid-base solution in equilibrium?",
        "correct_choice": "At 25°C, [H₃O⁺] and [OH⁻] must always equal 1.0 × 10⁻¹⁴, regardless of whether an acid or base is present.",
        "correct_conception": "This choice correctly recognizes that Kw = 1.0 × 10⁻¹⁴ at 25°C regardless of the presence of acid or base.",
        "alternate_conceptions": [
            "While we generally refer to the pH scale as being within a range of 1 to 14, this is not an exclusive range. Additionally, acid/base strength is not defined by a specific pH. Kw describes the equilibrium reaction of the autoionization of water. Consider how the Keq and Kw are related to pH of a solution.",
            "This choice recognizes that Kw is related to the autoionization of water. However, because Kw is a form of Keq, it will have a constant value at a given temperature because the system is at equilibrium. Consider how Kw is related to pH.",
            "This choice recognizes that strong acids and bases dissociate completely, but water is a weak acid/base. Think about why water is not a strong acid or base.",
        ],
        "vocab_note": None,
    },
    35: {
        "text": "Which best describes the equilibrium of: H₂O(l) + HF(aq) ⇌ H₃O⁺(aq) + F⁻(aq), ΔH = 102 kJ/mol, Keq = 6.6 × 10⁻⁴?",
        "correct_choice": "There will be reactions in both directions, with mostly the reactants existing at equilibrium.",
        "correct_conception": "This choice correctly determines that at equilibrium, reactions occur in both directions and the small Keq means that there will be mostly reactants at equilibrium.",
        "alternate_conceptions": [
            "For equilibrium reactions, reactions occur in both directions at equilibrium. For equilibrium reactions, reactions occur in both directions the reaction is complete, and the reverse reaction will not occur. For equilibrium reactions, reactions occur in both directions at equilibrium. Consider what makes equilibrium reactions different from other types of reactions. Additionally, think about what the value of Keq can tell us about the relative amounts of reactants and products at equilibrium.",
            "For equilibrium reactions, reactions occur in both directions at equilibrium. Think about what the value of Keq can tell us about the relative amounts of reactants and products at equilibrium.",
            "This choice recognizes that at equilibrium, reactions occur in both directions, however the small Keq means that there will be mostly reactants at equilibrium. Consider the mathematical relationship that Keq is describing. Which reaction direction is favored when Keq is small?",
        ],
        "vocab_note": "Students often misinterpret small Keq as meaning mostly products; the magnitude-direction relationship needs explicit attention.",
    },
    36: {
        "text": "If you were to heat the HF(aq) + H₂O reaction (ΔH = 102 kJ/mol, Keq = 6.6 × 10⁻⁴), how would you expect the system to respond?",
        "correct_choice": "The rate of the forward reaction will increase more than the rate of the reverse reaction.",
        "correct_conception": "This choice correctly determines that the positive ΔH value means that the rate of the forward reaction will increase more than rate of the reverse when reaction is heated.",
        "alternate_conceptions": [
            "For this equilibrium reaction the positive ΔH value means that the rate of the forward reaction will increase more than the rate of the reverse when the reaction is heated. How will this impact the value of Q? How will this impact the value of K?",
            "This choice identifies that there will be some increase in reaction rate upon heating, however, the positive ΔH value means that the rate of the forward reaction will increase more than the rate of the reverse when the reaction is heated. What would occur if the ΔH value was negative?",
            "This choice identifies that one reaction direction will increase more than the other when the reaction is heated, however, positive ΔH value means that the rate of the forward reaction will increase more than the rate of the reverse when the reaction is heated. What would occur if the ΔH value was negative?",
        ],
        "vocab_note": None,
    },
    37: {
        "text": "Classify water in the following Bronsted-Lowry reaction: H₂CO₃(aq) + 2H₂O(l) ⇌ 2H₃O⁺(aq) + CO₃²⁻(aq)",
        "correct_choice": "H₂O is a weak base.",
        "correct_conception": "This choice correctly recognizes that in the presence of H2CO3, water will act as a weak base",
        "alternate_conceptions": [
            "While this choice has identified that in the presence of H2CO3, water will act as a base, it will act as a weak base rather than a strong base. Review the definitions of weak and strong bases and consider what characteristics of a water molecule would result in it acting as a weak base instead of a strong base.",
            "In the presence of H2CO3, water will act as a weak base. Water is amphoteric, meaning that it can act as a weak acid or weak base depending on the reaction conditions. Consider what characteristics of a water molecule contribute to it possessing this unique quality.",
            "While this choice has correctly identified that water is amphoteric, meaning that it can act as either a weak acid or a weak base, the reaction conditions allow us to determine what role water will play. What part of the reaction conditions presented in the questions would allow us to determine that here, water will act as a weak base.",
        ],
        "vocab_note": "Water's amphoteric nature is nuanced; be sure to not default to 'water is neutral' thinking.",
    },
    38: {
        "text": "Why does HCl dissociate completely in water whereas H₂CO₃ does not?",
        "correct_choice": "HCl has larger electronegativity differences between atoms than H₂CO₃.",
        "correct_conception": "This choice correctly identifies that the relative electronegativity differences determine the extent of dissociation for strong and weak acids",
        "alternate_conceptions": [
            "Strong acids like HCl dissociate completely in water whereas weak acids like H2CO3 do not due to the relative electronegativity differences between molecules/atoms in each acid. Consider the role that electronegativity differences play in attraction.",
            "While you have identified that HCl is a monoprotic acid and H2CO3 is a diprotic acid, the reason that HCl dissociates completely in water whereas H2CO3 does not is due to the relative electronegativity differences between atoms/molecules in each acid. Consider examples of monoprotic, weak acids that do not dissociate completely in water.",
            "Strong acids like HCl dissociate completely in water whereas weak acids like H2CO3 do not due to the relative electronegativity differences between molecules/atoms in each acid. Consider how protons, neutrons and electrons contribute to the electronegativity of an atom.",
        ],
        "vocab_note": "The 'weak bond = strong acid' alternate conception is pervasive; connecting bond polarity (from electronegativity) to acid strength helps.",
    },
}

# ── Tailored resources: mapped to ACs ───────────────────────────────
# Format: item_id → list of {ac, title, type, url, description, asset_note}
RESOURCES = {
    1: [
        {
            "title": "Isotopes and Atomic Mass",
            "type": "Simulation",
            "url": "https://phet.colorado.edu/en/simulations/isotopes-and-atomic-mass ",
            "description": "Simulation allowing you to explore how different subatomic particles impact isotope masses.",
            "asset_note": "You correctly understand that isotopes are related to atoms. Build on this to clarify which subatomic particle counts change and which stay the same.",
        },
    ],
    2: [
        {
            "title": "Valence and Core Electrons",
            "type": "Reading",
            "url": "https://chem.libretexts.org/Bookshelves/Inorganic_Chemistry/Map%3A_Inorganic_Chemistry_(Housecroft)/01%3A_Basic_Concepts-_Atoms/1.09%3A_The_Aufbau_Principle/1.9B%3A_Valence_and_Core_Electrons",
            "description": "Provides an explanation of the similarities and differences bewteen core and valence electrons with a worked example problem.",
            "asset_note": "Build on your understanding of how elecrtons are related to covalent bonding.",
        },
    ],
    3: [
        {
            "title": "Ionic Bonds and Coulomb's Law",
            "type": "Video",
            "url": "https://www.khanacademy.org/science/chemistry/chemical-bonds/x822131fc:bond-energy/v/ionic-bonds-and-coulombs-law",
            "description": "Describes how the strength of an ionic bond is related to the Coulomb's law and melting points of ionic compounds.",
            "asset_note": "You recognize that electrons behave differently in ionic vs. covalent bonds. Try working through the examples in the video to help futher clarify the details of this difference in behavior.",
        },
        {
            "title": "Ionic Bonds",
            "type": "Reading",
            "url": "https://chem.libretexts.org/Courses/Mendocino_College/Introduction_to_Chemistry_(CHM_200)/03%3A_Ionic_Compounds/3.02%3A_Ionic_Bonds",
            "description": "Describes how the role of electrostatic forces in ionic bonds and shows an example figure of an ionic lattice structure.",
            "asset_note": "You recognize that electrons behave differently in ionic vs. covalent bonds. Looking at the ionic lattice strecture of NaCl may help clarify how ionic and covalent compounds differ from each other.",
        },
    ],
    4: [
        {
            "title": "Covalent Bonding",
            "type": "Simulation",
            "url": "https://thinktv.pbslearningmedia.org/resource/lsps07.sci.phys.matter.covalentbond/covalent-bonding/",
            "description": "Scaffolded simulation walking through the process of covalent bond formation.",
            "asset_note": "You recognize that chemical bonds involve electrons. Try working and reading through the simulation to help solidify your reasoning about covalent bonds.",
        },
    ],
    5: [
        {
            "title": "Atomic Interactions",
            "type": "Simulation",
            "url": "https://phet.colorado.edu/en/simulations/atomic-interactions/about",
            "description": "Simulation showing interactive potential energy diagrams for different pairs of atoms.",
            "asset_note": "You are now familiar with the potential energy diagram for a pair of O atoms. Try to predict what the diagrams will look like for each different pair of atoms based on what you have learned.",
        },
        {
            "title": "Covalent Bonding",
            "type": "Simulation",
            "url": "https://thinktv.pbslearningmedia.org/resource/lsps07.sci.phys.matter.covalentbond/covalent-bonding/",
            "description": "Scaffolded simulation walking through the process of covalent bond formation.",
            "asset_note": "You are learning about the realtionship between potential energy and bond formation. Focus on reading and working through the potential energy diagram portion of the simulation to gain new insight into how this curve is constructed.",
        },
    ],
    6: [
        {
            "title": "Atomic Interactions",
            "type": "Simulation",
            "url": "https://phet.colorado.edu/en/simulations/atomic-interactions/about",
            "description": "Simulation showing interactive potential energy diagrams for different pairs of atoms.",
            "asset_note": "You recognize that this potential energy diagram shows repulsive and attractive forces at different points on the curve. Use this simulation to think about those forces between pairs of atoms.",
        },
        {
            "title": "Covalent Bonding",
            "type": "Simulation",
            "url": "https://thinktv.pbslearningmedia.org/resource/lsps07.sci.phys.matter.covalentbond/covalent-bonding/",
            "description": "Scaffolded simulation walking through the process of covalent bond formation.",
            "asset_note": "You are learning about the information that a potential energy diagram can provide about bond formation. Take a look at this simulation to help visualize what is happening to the atoms at different points on the curve.",
        },
    ],
    7: [
        {
            "title": "Molecule Shapes",
            "type": "Simulation",
            "url": "https://phet.colorado.edu/en/simulations/molecule-shapes",
            "description": "Simulation enabling you to visualize existing molecular structures and create your own structures to explore the roles of bonds and lone pairs in determining molecular shape.",
            "asset_note": "Looking at structures of molecules ou are familiar with is beneficial, but take a chance at building your own molecules and making predictions about their shapes.",
        },
        {
            "title": "Molecular Shapes",
            "type": "Simulation",
            "url": "https://thinktv.pbslearningmedia.org/resource/lsps07.sci.phys.matter.molecularshp/molecular-shapes/",
            "description": "Step-by-step simulation detailing the role of electrons in molecular shape.",
            "asset_note": "You know that electrons are important in determining molecular shape. Walk through this simulation to learn about the many different ways electrons can influence shape.",
        },
    ],
    8: [
        {
            "title": "Molecule Shapes",
            "type": "Simulation",
            "url": "https://phet.colorado.edu/en/simulations/molecule-shapes",
            "description": "Simulation enabling you to visualize existing molecular structures and create your own structures to explore the roles of bonds and lone pairs in determining molecular shape.",
            "asset_note": "Thinking about where electrons are localized in a molecule is an important chemistry skill you are developing. Use this simulation to make predictions about the role of electrons in molecular shape and evaluate your predictions with the visualizations.",
        },
        {
            "title": "Hybridization | sp, sp2, sp3",
            "type": "Video",
            "url": "https://youtu.be/hQk9xNU_2nU?si=ZloIJ9J1MIBYxPfw",
            "description": "Video from the Chad's Prep Youtube channel explaining orbital hybridization.",
            "asset_note": "Orbital hybridization is an abstract concept to think about. Remember to pause the video if needed to answer questions or draw sketches to follow along.",
        },
    ],
    9: [
        {
            "title": "Electrostatic Potential Maps and Bond Polarity",
            "type": "Video",
            "url": "https://youtu.be/Sd_2RwNE4iU?si=ROQJshGgkEbfKDWi",
            "description": "This video from The Organic Chemistry Tutor Youtube channel explains how to use electrostatic potential maps to think about bond polarity.",
            "asset_note": "Electrostatic potential maps are a useful tool when you know how to interpret them. This video gives sufficient background and additional information that may be useful in more advanced coursework as well.",
        },
        {
            "title": "Molecular Polarity",
            "type": "Video",
            "url": "https://youtu.be/NfXITji_xw4?si=iPxQptJjwxzIrhrb",
            "description": "This Khan Academy video offers real-world examples of where you may see polarity in your daily life and how paolrity can be visualized using electrostatic potential maps.",
            "asset_note": "You now know what an electrostatic potential map looks like for water. Use examples in this video to think about what it may look like for other molecules and what kind of information we can gain from this comparison.",
        },
    ],
    10: [
        {
            "title": "Molecule Polarity",
            "type": "Simulation",
            "url": "https://phet.colorado.edu/en/simulations/molecule-polarity/about",
            "description": "Simulation that allows you to visualize polarity of existing molecules or molecules you create in order to think about the localization of electrons.",
            "asset_note": "You are learning about the similarities and differences of core and electrons. Try applying that knowledge to thinking about polarity in this simulation.",
        },
    ],
    11: [
        {
            "title": "Polar & Non-polar Molecules",
            "type": "Video",
            "url": "https://youtu.be/PVL24HAesnc?si=KIJNNXTjs2GeJtFJ",
            "description": "This Crash Course Chemistry video explains how to determine whether a molecule is polar or non-polar and the implications of that in a real-world context.",
            "asset_note": "You are already thinking about how shape, partial charges, and polarity are related. Reflect on the visualizations and examples in this video to help think about the directionality of this relationship.",
        },
        {
            "title": "Polarity of bonds and molecules",
            "type": "Reading",
            "url": "https://chem.libretexts.org/Bookshelves/Organic_Chemistry/Organic_Chemistry_-Part_1_Fundamentals_(Malik)/01%3A_Bonding_and_structure/1.05%3A_Polarity_of_bonds_and_molecules",
            "description": "Reading and worked example problems explaining how polarity is related to IMFs.",
            "asset_note": "This reading provides an in-depth explanation of molecular polarity. It may provide more information than you may currently need but will be good to think about the implications of why polarity is an important concept in chemistry.",
        },
        {
            "title": "Don't Sweat It: How Moisture-Wicking Fabrics Keep You Cool and Dry",
            "type": "Reading",
            "url": "https://www.acs.org/education/chemmatters/articles/dont-sweat-it-how-moisture-wicking-fabrics-keep-you-cool-and-dry.html",
            "description": "This chemistry magazine article explains how molecular poalrity is related to the properties of materials in atheletic wear.",
            "asset_note": "When you consider how chemical concepts apply to your daily life, it can help to deeper your understanding about a topic.",
        },
    ],
    12: [
        {
            "title": "London dispersion forces introduction",
            "type": "Video",
            "url": "https://www.khanacademy.org/science/hs-chemistry/x2613d8165d88df5e:states-of-matter/x2613d8165d88df5e:intermolecular-forces/v/london-dispersion-forces-intro",
            "description": "This Khan Academy video talks about the role of electrons in London dispersion forces.",
            "asset_note": "There are different types of IMFs, but they share some underlying principles that help us think about the properties of different materials.",
        },
    ],
    13: [
        {
            "title": "Hydrogen Bonds: A Special Type of Attraction",
            "type": "Simulation",
            "url": "https://learn.concord.org/resources/769/hydrogen-bonds-a-special-type-of-attraction",
            "description": "Click preview on the page to access a simulation showing hydrogen bonding between water molecules at a rang of temperatures. ",
            "asset_note": "You interact with water in various states of matter on a daily basis. Use this simulation to consider the role that hydrogen bonding is playing in your experiences with water.",
        },
       
    ],
    14: [
        {
            "title": "London Dispersion Forces & Temporary Dipole - Induced Dipole Interactions - Intermolecular Forces",
            "type": "Video",
            "url": "https://youtu.be/yIuJfHOVh48?si=5HUyNOPmj4GJ1a1w",
            "description": "This video from The Organic Chemistry Tutor describes the role of dipoles in London dispersion forces and other IMFs.",
            "asset_note": "London dispersion forces are a type of IMF that you will encounter often in chemistry. Use this video to help solidify your understanding of how they work.",
        },
    ],
    15: [
        {
            "title": "London Dispersion Forces",
            "type": "Video",
            "url": "https://www.sketchy.com/mcat-lessons/london-dispersion-forces-dipole-dipole-interactions-and-hydrogen-bonds",
            "description": "This video walks through a detailed mneumonic to help you think about London dispersion forces.",
            "asset_note": "This is likely a type of video that you are not familar with, but the example it gives could be a great study strategy. Try to come up with similar examples for other chemistry concepts.",

        },
    ],
    16: [
        {
            "title": "The Boiling Point Trap!",
            "type": "Video",
            "url": "https://youtube.com/shorts/OW3ottcGD6c?si=3sfeD8_duaUIqQ26",
            "description": "This Youtube short quickly decribes what is happening at the molecular level when water boils.",
            "asset_note": "After reviewing this short, try answering the question it poses at the end and comapre answers with a classmate.", 
        },
         {
            "title": "Hydrogen Bonds: A Special Type of Attraction",
            "type": "Simulation",
            "url": "https://learn.concord.org/resources/769/hydrogen-bonds-a-special-type-of-attraction",
            "description": "Click preview on the page to access a simulation showing hydrogen bonding between water molecules at a range of temperatures. ",
            "asset_note": "Use this simulation to slow down and think about what is happening at the molecular level when water is heated and phase change occurs.",
        },
    ],
    17: [
        {
            "title": "Melting and Boiling",
            "type": "Simulation",
            "url": "https://thinktv.pbslearningmedia.org/resource/arct15-sci-meltingboiling/melting-and-boiling-simulation/",
            "description": "This step-by-step simulation details what is occuring at a molecular level when a substance experineces a phase change.",
            "asset_note": "You know that heating a substance changes its behavior. Carefully go through this simulation to help distinguish temperature from energy input as it is related to phase change.",
        },
    ],
    18: [
        {
            "title": "Hydrogen Bonds: A Special Type of Attraction",
            "type": "Simulation",
            "url": "https://learn.concord.org/resources/769/hydrogen-bonds-a-special-type-of-attraction",
            "description": "Click preview on the page to access a simulation showing hydrogen bonding between water molecules at a range of temperatures. ",
            "asset_note": "Use this simulation to slow down and think about what the differences in what is happening at the molecular level for water through phase changes.",
        },
        {
            "title": "Fighting Frost WIth Ice",
            "type": "Reading",
            "url": "https://www.acs.org/education/chemmatters/articles/fighting-frost-with-ice.html",
            "description": "This chemistry magazine article talks about how the chemistry of IMFs helped to inspire methods of protecting crops during icy weather.",
            "asset_note": "When you consider how chemical concepts apply to your daily life, it can help to deeper your understanding about a topic.",
        },
    ],
    19: [
        {
            "title": "States of Matter",
            "type": "Simulation",
            "url": "https://phet.colorado.edu/en/simulations/states-of-matter/about",
            "description": "Click through this simulation to help visualize that the properties of individual water molecules stay the same even during phase change.",
            "asset_note": "You have learned a lot about change in different science classes so far. Build upon what you have learned about chemical and physical changes to think about the phase changes of water at the molecular scale.",
        },
        {
            "title": "States of Matter and Phase Changes",
            "type": "Simulation",
            "url": "https://teachchemistry.org/classroom-resources/states-of-matter-and-phase-changes-simulation",
            "description": "This simulation quiz helps to break down what is occuring at the molecular scale during different phase changes.",
            "asset_note": "Self-assessment is a great way to review material to ensure understanding. Use this simulation as an opportunity to evaluate your foundational knowledge about phase change.",
        },
    ],
    20: [
        {
            "title": "Gas Properties",
            "type": "Simulation",
            "url": "https://phet.colorado.edu/sims/html/gas-properties/latest/gas-properties_all.html",
            "description": "Interactive simulation allowing you to observe how temperature changes affect the speed distribution of gas molecules in real time.",
            "asset_note": "You were able to recognize that increasing temperature will cause a change to the system that will be reflected in the shape of the curve. Use the simulation to show the widening of the distribution alongside the shift.",
        },
    ],
    21: [
        {
            "title": "Heating curve for water",
            "type": "Video",
            "url": "https://www.khanacademy.org/science/ap-chemistry-beta/x2eef969c74e0d802:thermodynamics/x2eef969c74e0d802:energy-of-phase-changes/v/heating-curve-for-water",
            "description": "This Khan Academy video walks through what is happening at each point on a heating curve for water.",
            "asset_note": "Heating curves can be a new way to think about processes that you are very familiar with in your daily life. Use this video to slow down and reflect on how your own experiences with water can be explained by thinking with a heating curve.",
        },
        {
            "title": "Fighting Frost With Ice",
            "type": "Reading",
            "url": "https://www.acs.org/education/chemmatters/articles/fighting-frost-with-ice.html",
            "description": "This chemistry magazine article talks about how the underlying chemical principles associated with phase change helped to inspire methods of protecting crops during icy weather.",
            "asset_note": "When you consider how chemical concepts apply to your daily life, it can help to deeper your understanding about a topic.",
        },
    ],
    22: [
        {
            "title": "The Diatomic Elements",
            "type": "Reading",
            "url": "https://www.labxchange.org/library/items/lb:LabXchange:17c14aed:html:1",
            "description": "Explanation of what diatomic elements are and common examples that are abundant on Earth.",
            "asset_note": "You are learning many different ways to visualy represent chemical reactions. Be sure to check for consistency across different representations to work towards more scientifically accurate representations to suuport your reasoning about chemical reactions.",
        },
    ],
    23: [
        {
            "title": "Bond Energies",
            "type": "Reading",
            "url": "https://chem.libretexts.org/Bookshelves/Physical_and_Theoretical_Chemistry_Textbook_Maps/Supplemental_Modules_(Physical_and_Theoretical_Chemistry)/Chemical_Bonding/Fundamentals_of_Chemical_Bonding/Bond_Energies",
            "description": "This reading defines the relationship between bonds and chemical energy while providing some worked example problems to test your understanding.",
            "asset_note": "You understand that energy and bonds are connected. Use this reading to think about the directionality: breaking requires energy input, while forming releases it. The net sign depends on which is larger.",
        },
    ],
    24: [
        {
            "title": "Introduction to entropy",
            "type": "Video",
            "url": "https://www.khanacademy.org/science/biology/energy-and-enzymes/the-laws-of-thermodynamics/v/introduction-to-entropy",
            "description": "This video from the biology Khan Academy series describes what entropy is at the atomic level and compares this definition with some of the metaphors commonly used to describe entropy.",
            "asset_note": "You are learning that entropy and randomness are not necessarily the same thing. Remember to be precise with the language you are using to describe abstract chemical concepts in order to communicate all the science that you are learning.",
        },
    ],
    25: [
        {
            "title": "Spontaneous Reactions and Free Energy",
            "type": "Reading",
            "url": "https://chem.libretexts.org/Courses/University_of_Kentucky/CHE_103%3A_Chemistry_for_Allied_Health_(Soult)/11%3A_Properties_of_Reactions/11.05%3A_Spontaneous_Reactions_and_Free_Energy",
            "description": "Describes how entropy, enthalpy, and Gibb's free energy are conceptually and mathematically related to the spontaneity of a reaction",
            "asset_note": "You recognize that you can use thermodynamic properties to make predictions about the spontaneity of a reaction. Think about implications of the Gibb's free energy equation as it is realted to temperature to strengthen your understanding of the relationship.",
        },
    ],
    26: [
        {
            "title": "Free Energy",
            "type": "Reading",
            "url": "https://chem.libretexts.org/Bookshelves/General_Chemistry/Chemistry_-_Atoms_First_2e_(OpenStax)/12%3A_Thermodynamics/12.05%3A_Free_Energy",
            "description": "Reading and worked examples on the topic of determining Gibb's free energy for a reaction.",
            "asset_note": "Free energy curves may be a new data visualization for you. Consider what information can be determined about the reaction from thinking about Keq value and the free energy.",
        },
    ],
    27: [
        {
            "title": "The equilibrium constant K",
            "type": "Reading",
            "url": "https://www.khanacademy.org/science/chemistry/chemical-equilibrium/equilibrium-constant/a/the-equilibrium-constant-k",
            "description": "Review of what the equilibrium constant is and what kinds of information it can give us about equilibrium reactions.",
            "asset_note": "Understanding the mathematcal relationship that the equilibrium constant describes will help you strengthen your reasoning about equilibrium reactions.",
        },
    ],
    28: [
        {
            "title": "Kinetics vs Thermodynamics",
            "type": "Video",
            "url": "https://youtu.be/Yl3q5UOqUkw?si=YpU8JQwmZga6AMdY",
            "description": "Short video comparing what kinetics and thermodynamics can each tell you about a chemical reaction",
            "asset_note": "You have been learning a lot about chemistry through the lenses of kinetics and thermodynamics. The concepts and math associated with kinetics and thermodynamics may seem similar, but the each provide distinctly different information about a chemical reaction.",
        },
    ],
    29: [
        {
            "title": "Comparing Thermodynamics and Kinetics",
            "type": "Reading",
            "url": "https://chem.libretexts.org/Bookshelves/General_Chemistry/Book%3A_General_Chemistry%3A_Principles_Patterns_and_Applications_(Averill)/18%3A_Chemical_Thermodynamics/18.07%3A_Comparing_Thermodynamics_and_Kinetics",
            "description": "Reading a worked example problems focused on helping you reason through the different information that thermodyanmic and kinetic quantities give you about a chemical reaction.",
            "asset_note": "You are working towards understanding distinction between whether a reaction is favorable and how fast it proceeds. It is important to be very precise with the language you use to describe chemical reactions.",
        },
    ],
    30: [
        {
            "title": "Reaction order",
            "type": "Reading",
            "url": "https://chem.libretexts.org/Bookshelves/Physical_and_Theoretical_Chemistry_Textbook_Maps/Supplemental_Modules_(Physical_and_Theoretical_Chemistry)/Kinetics/03%3A_Rate_Laws/3.03%3A_The_Rate_Law/3.3.03%3A_Reaction_Order",
            "description": "Reading and sample problems about determining and interpreting rate order of a reaction.",
            "asset_note": "It can be easy to confuse rate order to be the same as the reaction coefficients. Use this reflection and what you can recall from lecture to build toward the idea that reaction order must be determined experimentally and reflects the mechanism of a reaction, not balanced equation coefficients.",
        },
    ],
    31: [
        {
            "title": "First Law of Thermodynamics, Basic Introduction - Internal Energy, Heat and Work",
            "type": "Video",
            "url": "https://youtu.be/NyOYW07-L5g?si=aKl8ouSQMkVivMEC",
            "description": "Video from The Organic Chemistry Tutor Youtube channel detailing what chemcical concepts are described by the first law of thermodynamics.",
            "asset_note": "While the first law of thermodynamics gives us a lot of important information about the nature of chemistry, it cannot tell us everything. The more you learn about what information it can tell us, the better you will become at determining its limits.",
        },
        {
            "title": "1st Law of Thermodynamics",
            "type": "Reading",
            "url": "https://chem.libretexts.org/Bookshelves/Physical_and_Theoretical_Chemistry_Textbook_Maps/Supplemental_Modules_(Physical_and_Theoretical_Chemistry)/Thermodynamics/The_Four_Laws_of_Thermodynamics/First_Law_of_Thermodynamics",
            "description": "Short reading with worked example problems reasoning about the mathematical relationship described by the first law of thermodynamics.",
            "asset_note": "Sometimes thinking about the math behind a chemical concept can help strengthen your understanding and reasoning about it. Attempt working through the example problems without viewing the solutions first.",
        },
    ],
    32: [
        {
            "title": "Reversible Reactions",
            "type": "Simulation",
            "url": "https://phet.colorado.edu/en/activities/3948",
            "description": "PhET simulaton that can be used to explore temperature at the atomic level and how that relates to the entropy of a reaction.",
            "asset_note": "The second law of thermodynamics, just like the first, can give us a lot of valuable information about a reaction, but it also has limitations. Think about what kinds of information the second law can and cannot give us.",
        },
    ],
    33: [
        {
            "title": "Equilibrium Q vs K",
            "type": "Video",
            "url": "https://youtube.com/shorts/5aDobhv1Ic4?si=34f_pffAjTLpqdZC",
            "description": "Youtube short comparing Q and K for a given reaction.",
            "asset_note": "Being able to reason through the different information given by Q and K is an important skill you are developing for thinking about equilibrium reactions.",
        },
    ],
    34: [
        {
            "title": "Intro to Equilibrium",
            "type": "Video",
            "url": "https://youtu.be/JLJ8KXyIdes?si=o75ILTCIlZCRyCB6 ",
            "description": "Short video explaining the autoionzation of water as an equilibrium reaction",
            "asset_note": "It can feel like Kw is an entirely new concept to learn, but think about it in terms of how you think about Keq. They work in the same way, but Kw is inly for water.",
        },
    ],
    35: [
        {
            "title": "What is Chemical Equilibrium",
            "type": "Video",
            "url": "https://pubs.acs.org/doi/full/10.1021/ed100846k",
            "description": "Video from Ted-Ed describing how to think about equilibrium using a metaphor of a crowded street.",
            "asset_note": "You can think about the answer to this question by reasoning with the Keq value, but you can also check your reasoning by considering the fact that HF is a weak acid. Consider how the two ideas are related and think of other ways to spot-check your reasoning when working on chemistry problems.",
        },
        {
            "title": "The equilibrium constant K",
            "type": "Reading",
            "url": "https://www.khanacademy.org/science/chemistry/chemical-equilibrium/equilibrium-constant/a/the-equilibrium-constant-k",
            "description": "Review of what the equilibrium constant is and what kinds of information it can give us about equilibrium reactions.",
            "asset_note": "Understanding the mathematcal relationship that the equilibrium constant describes will help you strengthen your reasoning about equilibrium reactions.",
        },
    ],
    36: [
        {
            "title": "Le Chatelier's Principle - Iron (III) Thiocyanate",
            "type": "Video",
            "url": "https://youtu.be/T97YyD72smk?si=v0If_RgAhBgE0fkb",
            "description": "Video of a lab demonstration showing the implications of Le Chatlier's principle in action.",
            "asset_note": "Making connections between lab and lecture content can strengthen your understanding of abstract chemistry concepts.",
        },
    ],
    37: [
        {
            "title": "Water as Both an Acid and a Base",
            "type": "Reading",
            "url": "https://chem.libretexts.org/Courses/Saint_Francis_University/CHEM_113%3A_Human_Chemistry_I_(Muino)/10%3A_Acids_and_Bases/10.04%3A_Water_as_Both_an_Acid_and_a_Base",
            "description": "Reading and example problems about the amphiprotic nature of water.",
            "asset_note": "Becoming familar with the definitions of Bronsted-Lowry acids and bases will strengthen your reasoning about why water can act as either an acid or a base depending on context.",
        },
    ],
    38: [
        {
            "title": "How does electronegativity affect pKa",
            "type": "Video",
            "url": "https://youtu.be/ltZ6hiDVt3Q?si=9rpeGrP-ndyqY-zm",
            "description": "Video describing how electronegativity is related to acid strength.",
            "asset_note": "This video description says it is for organic chemistry, but you are capable of understanding the topics it discusses.",
        },
    ],
}


# ── Correct answer key ────────────────────────────────────────────────────────
CORRECT_ANSWERS = {
    1: 3, 2: 2, 3: 3, 4: 3, 5: 2, 6: 2, 7: 3, 8: 2, 9: 1, 10: 2,
    11: 3, 12: 2, 13: 1, 14: 3, 15: 3, 16: 4, 17: 3, 18: 2, 19: 4, 20: 1,
    21: 1, 22: 1, 23: 4, 24: 4, 25: 2, 26: 2, 27: 2, 28: 4, 29: 4, 30: 3,
    31: 4, 32: 2, 33: 3, 34: 3, 35: 4, 36: 3, 37: 1, 38: 1,
}

# ── Answer choice text shown to students ─────────────────────────────────────
# Keys: question number -> {choice number: text}. A=1, B=2, C=3, D=4.
# You only need to add the WRONG choices. The correct choice is filled in
# automatically from ITEMS[...]["correct_choice"], unless you also list it here
# (do that if the wording in ITEMS differs from what students saw).
ANSWER_CHOICES = {
    1: {
        1: "D2O contains more electrons than H2O.",
        2: "D2O takes up more physical space than H2O.",
        4: "D2O contains more protons than H2O.",
    },
    2: {
        1: "Core and valence electrons are shared in the polar covalent bond.",
        3: "Core and valence electrons are shared in the nonpolar covalent bond.",
        4: "Core electrons do not participate, and valence electrons are shared in a nonpolar covalent bond.",
    },
    3: {
        1: "Ionic bonding also shares electrons between the two atoms but more unevenly.",
        2: "Ionic bonds form molecules by transferring electrons between two atoms.",
        4: "Ionic bonding occurs between a metal and a nonmetal atom."
    },
    4: {
        1: "H is positively charged, and O is negatively charged.",
        2: "Oxygen needs to fill its valence shell.",
        4: "Oxygen is more electronegative and attracts hydrogen’s electron to itself.",
    },
    5: {
        1: "A",
        3: "C",
    },
    6: {
        1: "There are zero net forces at A, net attractive forces at B, and net repulsive forces at C.",
        3: "There are net attractive forces at A, zero net forces at B, and net repulsive forces at C",
        4: "There are net attractive forces at A, net repulsive forces at B, and zero net forces at C.",
        5: "There are net repulsive forces at A, net zero forces at B, and net attractive forces at C.",
    },
    7: {
        1: "Primarily the lone pairs, since they take up more space than bonds.",
        2: "Primarily the bonds, since they exist between two atoms.",
    },
    8: {
        1: "a",
        3: "c",
        4: "d",
    },
    9: {
        2: "b",
        3: "c",
    },
    10: {
        1: "All of the electrons (core and valence) will be more localized around the oxygen atom because oxygen has a charge of -2 and hydrogen has a charge of +1.",
        3: "Core electrons are more localized around their parent atom. Valence electrons are evenly distributed over the molecule because it is a covalently bonded molecule.",
        4: "Core electrons are more localized around their parent atom. It is not possible to know where the valence electrons are because they are constantly moving.",
    },
    11: {
        1: "Partial charges, not shape, determine the polarity of the molecule.",
        2: "Partial charges determine the shape and polarity of the molecule.",
        4: "Polarity and shape determine partial charges of the molecule.",
    },
    12: {
        1: "They are only present between polar molecules.",
        3: "They only occur between two different types of molecules.",
        4: "They are the attractions between atoms within a molecule.",
    },
    13: {
        2: "There are hydrogen bonds between 2 and 5.",
        3: "There are hydrogen bonds between 1 and 2.",
        4: "There are hydrogen bonds between 3 and 6.",
    },
    14: {
        1: "The polar bonds cause a permanent uneven distribution of electrons that induces permanent dipoles in neighboring molecules.",
        2: "An instantaneous uneven distribution of electrons attracts to the permanent dipoles in neighboring molecules.",
        4: "The polar bonds cause a permanent uneven distribution of electrons that attracts to permanent dipoles in neighboring molecules.",
    },
    15: {
        1: "Electron clouds fluctuate so the relatively positive charge and the relatively negative charge cause them to attract to each other.",
        2: "Both of the electron clouds experience temporary fluctuations at the same time so that they attract to each other.",
        4: "Electron clouds will initially repel each other and attract to each other once the repulsion is overcome.",
    },
    16: {
        1: "The bubbles contain air.",
        2: "The bubbles contain oxygen.",
        3: "The bubbles contain hydrogen.",
    },
    17: {
        1: "H2O molecules gain energy resulting in an increase in temperature, and then a phase change to gas.",
        2: "H2O molecules gain energy resulting in a phase change to gas, and then temperature increases.",
    },
    18: {
        1: "Liquid water has greater kinetic energy than solid water.",
        3: "The liquid exists at a higher temperature than the solid.",
        4: "The liquid is more dependent on atmospheric pressure than the solid.",
    },
    19: {
        1: "The gas phase H2O molecule has less density than the solid H2O molecule.",
        2: "The gas phase H2O molecule is higher in temperature than the solid H2O molecule.",
        3: "The gas phase H2O molecule has more space between H and O than the solid H2O molecule.",
    },
    20: {
        2: "The maximum will decrease because the number of molecules decreases as they move at higher speeds.",
        3: "The area under the curve will increase because the average speed of the molecules is increasing.",
        4: "The maximum would shift right, and the curve shape will remain the same because kinetic energy is dependent on temperature.",
    },
    21: {
        2: "The energy input in A and B increases kinetic energy to change phases.",
        3: "The energy input in A and B is required because it takes time to change phases.",
        4: "The energy input in A and B is required to break bonds in water molecules to change phases.",
    },
    22: {
        2: "b",
        3: "c",
        4: "d",
    },
    23: {
        1: "Because the energy released by breaking bonds in reactants is greater than the energy required to form bonds in water.",
        2: "Because the energy required to break bonds in reactants is greater than the energy required to form bonds in water.",
        3: "Because the energy released by breaking bonds in reactants is greater than the energy released by forming bonds in water.",
    },
    24: {
        1: "The change in entropy is positive because entropy is determined by random movement of molecules in the system.",
        2: "The change in entropy is negative because entropy is determined by random movement of molecules in the system.",
        3: "The change in entropy is positive because entropy is determined by the number of ways to distribute energy in the system.",
    },
    25: {
        1: "It will be spontaneous at all temperatures.",
        3: "It will be spontaneous at high temperatures.",
        4: "It will be nonspontaneous at all temperatures.",
    },
    26: {
        1: "a",
        3: "c",
    },
    27: {
        1: "The reaction will reach equilibrium very quickly.",
        3: "There will be primarily hydrogen and oxygen at equilibrium.",
        4: "There will be equivalent amounts of reactants (hydrogen and oxygen) and products (water) at equilibrium.",
    },
    28: {
        1: "Exothermic reactions are faster than endothermic reactions.",
        2: "Endothermic reactions are faster than exothermic reactions.",
        3: "The reactions occur at the same rate.",
    },
    29: {
        1: "Enthalpy because exothermic reactions proceed faster than endothermic reactions.",
        2: "Entropy because more spontaneous reactions proceed faster than less spontaneous reactions.",
        3: "Gibbs free energy because more favorable reactions proceed faster than less favorable reactions.",
    },
    30: {
        1: "The change in concentration of reactants over time.",
        2: "The reaction rate is proportional to the concentration of O2.",
        4: "The stoichiometric ratios of reactants.",
    },
    31: {
        1: "The gases will stay in the separate bulbs because mixing requires heat.",
        2: "The gases will mix because increasing the movement of gas molecules corresponds to an increase in heat.",
        3: "The gases will mix to react to form water because this reaction is exothermic.",
    },
    32: {
        1: "The gases will mix causing the volume to increase, so the entropy will increase.",
        3: "The gases will mix and react to form water, so entropy will increase.",
        4: "The gases will mix and total pressure will remain constant, so entropy will stay the same.",
    },
    33: {
        1: "There is primarily H2 and O2 present.",
        2: "There is primarily H2O present.",
        4: "There are equal concentrations of H2, O2, and H2O.",
    },
    34: {
        1: "A solution with a strong acid cannot have a pH below 1, and with a strong base cannot have pH above 14.",
        2: "A solution with a strong acid or strong base can change the pH of water by suppressing the auto-ionization of water.",
        4: "At 25°C, [H3O+] and [OH-] will only equal 1.0 x 10-14 in the presence of a strong acid or base as they dissociate completely.",
    },
    35: {
        1: "Once the reaction is complete, the products will not go back to form the reactants.",
        2: "Once the reaction is complete, there will be equal amounts of products and reactants.",
        3: "There will be reactions in both directions, with mostly the products existing at equilibrium.",
    },
    36: {
        1: "The rate of the forward and reverse reaction will stay the same.",
        2: "The rate of the forward and reverse reactions will both increase by the same magnitude.",
        4: "The rate of the reverse reaction will increase more than the rate of the forward reaction.",
    },
    37: {
        2: "H2O is a strong base.",
        3: "H2O is neither acid nor base.",
        4: "H2O is either acid or base.",
    },
    38: {
        2: "HCl has weaker bonds than H2CO3.",
        3: "HCl is monoprotic whereas H2CO3 is diprotic.",
        4: "HCl has fewer valence electrons compared to H2CO3.",
    },
}


# ── URL helpers (OneDrive share links etc.) ──────────────────────────────────
def _is_url(s) -> bool:
    return isinstance(s, str) and s.startswith(("http://", "https://"))


def _is_onedrive_url(url: str) -> bool:
    """True for any OneDrive or SharePoint URL (personal or business)."""
    netloc = urllib.parse.urlparse(url).netloc.lower()
    return (
        netloc.endswith(".sharepoint.com")
        or netloc in ("1drv.ms", "onedrive.live.com")
    )


def _maybe_streamlit_cache(*, ttl: int):
    """Apply st.cache_data when running under Streamlit, no-op otherwise."""
    def decorator(func):
        try:
            import streamlit as st  # local import; data.py must be importable without Streamlit
            return st.cache_data(ttl=ttl, show_spinner=False)(func)
        except Exception:
            return func
    return decorator


def _sharepoint_download_url(share_url: str) -> str:
    """Convert a SharePoint share URL into a direct-download URL.

    Two transformations:
      1. Replace the document-viewer prefix (:x: for Excel, :w: for Word, etc.)
         with :b:, which routes through SharePoint's binary download handler
         instead of the JS-driven web viewer.
      2. Append ?download=1 so any remaining viewer logic streams bytes rather
         than rendering an HTML preview.
    """
    parsed = urllib.parse.urlparse(share_url)
    path = re.sub(r"^/:[a-z]:/", "/:b:/", parsed.path)
    query = parsed.query
    if "download=" not in query:
        query = (query + "&" if query else "") + "download=1"
    return urllib.parse.urlunparse(parsed._replace(path=path, query=query))


# Real-browser headers. SharePoint and OneDrive will serve a different
# (HTML viewer / bot wall) response to "scripty" user agents.
_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,"
        "application/octet-stream;q=0.8,*/*;q=0.5"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "identity",  # no gzip; pandas reads bytes directly
}


def _build_browser_opener() -> urllib.request.OpenerDirector:
    """Opener with a cookie jar so SharePoint redirect chains that require a
    session cookie don't break us mid-redirect."""
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def _looks_like_html(data: bytes) -> bool:
    head = data[:512].lstrip().lower()
    return head.startswith(b"<!doctype html") or head.startswith(b"<html") or b"<body" in head[:512]


def _fetch_url_bytes(url: str) -> bytes:
    """Fetch raw bytes with browser-y headers and cookie support."""
    opener = _build_browser_opener()
    req = urllib.request.Request(url, headers=_BROWSER_HEADERS)
    with opener.open(req, timeout=30) as resp:
        return resp.read()


@_maybe_streamlit_cache(ttl=300)
def _fetch_onedrive_bytes(share_url: str) -> bytes:
    """Download a OneDrive/SharePoint shared file (anonymous "anyone with link").

    Tries up to two paths because OneDrive backends differ:
      1. For SharePoint Business URLs (*.sharepoint.com): the share URL itself
         with ?download=1 appended usually streams the raw bytes.
      2. The legacy public shares API at api.onedrive.com works for personal
         OneDrive shortcuts (1drv.ms, onedrive.live.com) and sometimes for
         business shares.

    If both attempts return HTML, the institution likely forces sign-in
    regardless of share settings. We surface a specific error in that case
    so the instructor knows what to fix.
    """
    netloc = urllib.parse.urlparse(share_url).netloc.lower()
    encoded = base64.urlsafe_b64encode(share_url.encode("utf-8")).decode("ascii").rstrip("=")
    api_url = f"https://api.onedrive.com/v1.0/shares/u!{encoded}/root/content"

    attempts = []
    if netloc.endswith(".sharepoint.com"):
        attempts.append(_sharepoint_download_url(share_url))
    attempts.append(api_url)

    last_error: Exception | None = None
    for url in attempts:
        try:
            data = _fetch_url_bytes(url)
            if _looks_like_html(data):
                last_error = RuntimeError(
                    "OneDrive returned a sign-in or viewer page instead of the file."
                )
                continue
            return data
        except Exception as exc:
            last_error = exc
            continue

    raise RuntimeError(
        "OneDrive refused anonymous access. Most often this means the share "
        "is restricted to people in your organization (despite the dialog "
        "saying 'Anyone with the link'), or your tenant blocks anonymous "
        "downloads. Open the file in OneDrive, click Share, and verify that "
        "'Anyone with the link' is selected and that 'Block download' is OFF. "
        "If the issue persists, your IT may have a tenant-wide policy "
        "blocking anonymous access. "
        f"Underlying error: {last_error}"
    )


def _open_excel_source(source):
    """Return either a local path or an in-memory file-like object that
    pd.read_excel can consume."""
    if _is_url(source):
        if _is_onedrive_url(source):
            return io.BytesIO(_fetch_onedrive_bytes(source))
        # Generic public URL.
        with urllib.request.urlopen(source, timeout=30) as resp:
            return io.BytesIO(resp.read())
    return source


# ── Real data loader ──────────────────────────────────────────────────────────
def load_real_data(filepath_or_url):
    """
    Load student response data from the Water Instrument Excel file.
    Accepts either a local file path or an http(s) URL (e.g. a OneDrive share).
    Columns: Q1-Q38 (answer choice, 1-indexed), QA1-QA38 (confidence, 1-5).

    Each row in the returned DataFrame has, in addition to the legacy fields:
        choice_counts: dict like {1: 11, 2: 7, 3: 28, 4: 0}  raw count per choice A..D
        prominent_choice: int (1..4) or None  the choice number of the prominent AC
    """
    raw = pd.read_excel(_open_excel_source(filepath_or_url))
    rows = []
    for item_id, item in ITEMS.items():
        col = f"Q{item_id}"
        conf_col = f"QA{item_id}"
        if col not in raw.columns:
            continue
        responses = raw[col].dropna()
        n = len(responses)
        if n == 0:
            continue
        correct_choice = CORRECT_ANSWERS[item_id]
        cc_pct = round((responses == correct_choice).mean() * 100)

        # NEW: per-choice raw counts (always slots for A..D, missing → 0)
        choice_counts = {c: int((responses == c).sum()) for c in range(1, 5)}

        all_choices = sorted(responses.unique())
        wrong_choices = [c for c in all_choices if c != correct_choice]
        ac_pcts = []
        for choice in wrong_choices:
            pct = round((responses == choice).mean() * 100)
            ac_pcts.append(pct)

        n_acs = len(item["alternate_conceptions"])
        while len(ac_pcts) < n_acs:
            ac_pcts.append(0)
        ac_pcts = ac_pcts[:n_acs]

        ac_pcts_sorted = sorted(ac_pcts, reverse=True)

        # Per-choice prominence: any wrong choice within 15 points of the
        # correct choice's percentage is flagged as prominent. An item can
        # have zero, one, or several prominent ACs.
        prominent_choices = []
        if cc_pct < 85 and n > 0:
            for c in range(1, 5):
                if c == correct_choice:
                    continue
                c_pct = round(choice_counts.get(c, 0) / n * 100)
                if c_pct >= cc_pct - 15:
                    prominent_choices.append(c)

        prominent = len(prominent_choices) > 0

        # Backwards-compatible single field: the most-chosen prominent choice.
        wrong_counts = {c: choice_counts.get(c, 0) for c in prominent_choices}
        prominent_choice = (
            max(wrong_counts, key=wrong_counts.get) if wrong_counts else None
        )

        conf_mean = None
        if conf_col in raw.columns:
            conf_vals = raw[conf_col].dropna()
            if len(conf_vals) > 0:
                conf_mean = round(conf_vals.mean(), 2)

        row = {
            "item_id": item_id,
            "cc_pct": cc_pct,
            "n_students": n,
            "prominent_ac": prominent,
            "prominent_ac_label": item["alternate_conceptions"][0] if prominent else None,
            "conf_mean": conf_mean,
            "choice_counts": choice_counts,
            "prominent_choice": prominent_choice,
            "prominent_choices": prominent_choices,
        }
        for i, p in enumerate(ac_pcts_sorted):
            row[f"ac{i+1}_pct"] = p
        rows.append(row)

    return pd.DataFrame(rows)


# ── Demo dataset generator (fallback if no data file found) ──────────────────
def generate_demo_data(seed=42, n_students=46):
    rng = np.random.default_rng(seed)
    rows = []
    for item_id, item in ITEMS.items():
        n_acs = len(item["alternate_conceptions"])
        prominent = rng.random() > 0.45
        if prominent:
            cc_pct = rng.integers(20, 50)
            remaining = 100 - cc_pct
            ac_pcts = sorted(rng.dirichlet(np.ones(n_acs)) * remaining, reverse=True)
        else:
            cc_pct = rng.integers(55, 90)
            remaining = 100 - cc_pct
            ac_pcts = sorted(rng.dirichlet(np.ones(n_acs)) * remaining, reverse=True)
        ac_pcts = [round(p) for p in ac_pcts]
        total = cc_pct + sum(ac_pcts)
        ac_pcts[0] += 100 - total

        # Build per-choice raw counts. Items with fewer ACs leave later slots at 0.
        correct_choice = CORRECT_ANSWERS[item_id]
        choice_counts = {c: 0 for c in range(1, 5)}
        choice_counts[correct_choice] = int(round(cc_pct * n_students / 100))

        # Wrong choices come from {1,2,3,4} minus the correct one. We only fill
        # n_acs of them so items with 2 ACs leave one slot at 0 (matches reality).
        wrong_choices = [c for c in range(1, 5) if c != correct_choice]
        # Shuffle so the prominent AC isn't always assigned to the same letter.
        shuffled = list(ac_pcts)
        rng.shuffle(shuffled)
        for choice, pct in zip(wrong_choices, shuffled):
            choice_counts[choice] = int(round(pct * n_students / 100))

        # Per-choice prominence (same threshold as load_real_data so demo and
        # real data behave identically). Multiple wrong choices can be flagged.
        prominent_choices = []
        if cc_pct < 85 and n_students > 0:
            for c in range(1, 5):
                if c == correct_choice:
                    continue
                c_pct = round(choice_counts.get(c, 0) / n_students * 100)
                if c_pct >= cc_pct - 15:
                    prominent_choices.append(c)

        prominent = len(prominent_choices) > 0
        wrong_counts = {c: choice_counts.get(c, 0) for c in prominent_choices}
        prominent_choice = (
            max(wrong_counts, key=wrong_counts.get) if wrong_counts else None
        )

        rows.append({
            "item_id": item_id,
            "cc_pct": cc_pct,
            "n_students": n_students,
            "conf_mean": None,
            **{f"ac{i+1}_pct": p for i, p in enumerate(ac_pcts)},
            "prominent_ac": prominent,
            "prominent_ac_label": item["alternate_conceptions"][0] if prominent else None,
            "choice_counts": choice_counts,
            "prominent_choice": prominent_choice,
            "prominent_choices": prominent_choices,
        })
    return pd.DataFrame(rows)


# ── Primary data loader ───────────────────────────────────────────────────────
# Resolution order for "what file should I read?":
#   1. st.session_state["data_path"]  (set by auth.require_login per logged-in user)
#   2. APP_ROOT/Formatted_IF_Data_for_App.xlsx   (legacy single-file install)
#   3. Demo data (generated)
APP_ROOT = os.path.dirname(os.path.abspath(__file__))
LEGACY_DATA_FILE = os.path.join(APP_ROOT, "Formatted_IF_Data_for_App.xlsx")


def _resolve_data_path():
    """Return what the current session should load, or None for demo.

    Resolution order:
      1. st.session_state['data_path'] (set by auth.require_login per user).
         May be either a local file path or an http(s) URL such as a OneDrive
         share. URLs are returned as-is; paths are returned only if the file
         exists on disk.
      2. legacy single-file install at the repo root.
      3. None, which triggers the demo dataset.
    """
    try:
        import streamlit as st  # local import keeps data.py importable outside Streamlit
        target = st.session_state.get("data_path")
        if target:
            if _is_url(target):
                return target
            if os.path.exists(target):
                return target
    except Exception:
        pass
    if os.path.exists(LEGACY_DATA_FILE):
        return LEGACY_DATA_FILE
    return None


def get_data():
    """Returns (df, is_real). is_real is True when a real data file was loaded.
    Falls back to demo data and surfaces a warning if the configured source
    cannot be reached."""
    target = _resolve_data_path()
    if target:
        try:
            return load_real_data(target), True
        except Exception as exc:
            try:
                import streamlit as st
                st.warning(
                    f"Could not load your data from `{target}`: {exc}. "
                    "Showing demo data until this is fixed."
                )
            except Exception:
                pass
    return generate_demo_data(), False


def get_ac_color(is_prominent):
    """Backwards-compatible helper. Prefer importing AC_COLOR / AC_FADED_COLOR directly."""
    return AC_COLOR if is_prominent else AC_FADED_COLOR
