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
            "ac": "The number of molecules decreases as they move at higher speeds",
            "title": "Investigating first-year undergraduate chemistry students' reasoning with reaction coordinate diagrams when choosing among particulate-level reaction mechanisms",
            "type": "Research Article",
            "url": "https://pubs.rsc.org/en/content/articlehtml/2021/rp/d0rp00193g",
            "description": "Examines how students read and interpret distribution curves in chemistry, including misreadings of axes and curve shape changes.",
            "asset_note": "Students reading the y-axis as a count that decreases are reasoning about the graph. Redirect toward what the curve shape change means: the same molecules are redistributed across a broader speed range.",
        },
        {
            "ac": "At higher temperatures there is no change in variance, only an increase in average kinetic energy",
            "title": "PhET: Gas Properties Simulation",
            "type": "Simulation",
            "url": "https://phet.colorado.edu/sims/html/gas-properties/latest/gas-properties_all.html",
            "description": "Interactive simulation allowing students to observe how temperature changes affect the speed distribution of gas molecules in real time.",
            "asset_note": "Students who recognize the rightward shift are partially correct. Use the simulation to show the widening of the distribution alongside the shift.",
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
            "title": "Fighting Frost WIth Ice",
            "type": "Reading",
            "url": "https://www.acs.org/education/chemmatters/articles/fighting-frost-with-ice.html",
            "description": "This chemistry magazine article talks about how the underlying chemical principles associated with phase change helped to inspire methods of protecting crops during icy weather.",
            "asset_note": "When you consider how chemical concepts apply to your daily life, it can help to deeper your understanding about a topic.",
        },
    ],
    22: [
        {
            "ac": "Oxygen and hydrogen exist naturally as monatomic elements",
            "title": "What you see is what you learn? The role of visual model comprehension for academic success in chemistry",
            "type": "Research Article",
            "url": "https://pubs.rsc.org/en/content/articlehtml/2019/rp/c9rp00016j",
            "description": "Examines how students interpret particulate diagrams, including where monatomic vs. diatomic representations cause confusion.",
            "asset_note": "Students reading H2O as H + H + O are interpreting a real representation. Build toward the distinction between elemental symbols in a formula vs. the natural diatomic form of H and O.",
        },
    ],
    23: [
        {
            "ac": "Energy is released by breaking bonds in reactants",
            "title": "The Trouble with Chemical Energy: Why Understanding Bond Energies Requires an Interdisciplinary Systems Approach",
            "type": "Research Article",
            "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC3671656/",
            "description": "Addresses the deeply rooted misconception that breaking bonds releases energy, with discussion of instructional strategies.",
            "asset_note": "Students understand that energy and bonds are connected. Redirect the directionality: breaking requires energy input, while forming releases it. The net sign depends on which is larger.",
        },
    ],
    24: [
        {
            "ac": "Entropy is determined by randomness versus microstates; positive sign",
            "title": "Exploiting language in the teaching of entropy",
            "type": "Research Article",
            "url": "https://www.scientiasocialis.lt/jbse/files/pdf/vol10/27-35.Jeppsson_Vol.10_No.1.pdf",
            "description": "Analyzes how entropy language and metaphors shape student reasoning, and how to leverage everyday language productively.",
            "asset_note": "Students using 'randomness' are drawing on a real metaphor. Redirect toward microstates as a more precise framing that supports correct sign determination.",
        },
        {
            "ac": "Entropy is determined by randomness versus microstates; negative sign",
            "title": "Language aspects of engineering students' view of entropy",
            "type": "Research Article",
            "url": "https://pubs.rsc.org/en/content/pdf/article/2016/rp/c5rp00227c",
            "description": "Explores how different framings of entropy affect students' ability to reason about sign and direction of entropy change.",
            "asset_note": "Students who get the sign right but use randomness framing have arrived at the correct answer through an imprecise route. Build toward the microstate explanation for why fewer ways to distribute energy means negative delta S.",
        },
    ],
    25: [
        {
            "ac": "It will be spontaneous at all temperatures",
            "title": "Creating and testing an activity with interdisciplinary connections: entropy to osmosis",
            "type": "Research Article",
            "url": "https://pubs.rsc.org/en/content/pdf/article/2021/rp/d0rp00353k",
            "description": "Uses osmosis as an accessible context for reasoning about spontaneity and entropy, supporting temperature-dependent Gibbs analysis.",
            "asset_note": "Students who predict spontaneous at all temperatures are correctly reading the exothermic sign. Build toward why the negative entropy term eventually dominates at high temperatures.",
        },
        {
            "ac": "It will be spontaneous at high temperatures",
            "title": "Capturing student conceptions of thermodynamics and kinetics using writing",
            "type": "Research Article",
            "url": "https://pubs.rsc.org/en/content/pdf/article/2020/rp/c9rp00292h",
            "description": "Uses student writing to reveal reasoning about spontaneity, including temperature-dependent errors in Gibbs free energy application.",
            "asset_note": "Students who predict high temperature spontaneity may be overgeneralizing from entropy-driven reactions. Use sign analysis tables to help students work through each case systematically.",
        },
    ],
    26: [
        {
            "ac": "The net change in Gibbs free energy for the formation of water is zero",
            "title": "Determining Students' Conceptual Understanding Level of Thermodynamics",
            "type": "Research Article",
            "url": "https://files.eric.ed.gov/fulltext/EJ1094600.pdf",
            "description": "Assesses conceptual understanding of thermodynamic constructs including free energy curves and spontaneity.",
            "asset_note": "Students who choose delta G = 0 may be thinking of equilibrium. Build on this by distinguishing the equilibrium state from the reaction pathway: the large Keq tells us the curve is strongly downhill.",
        },
        {
            "ac": "Formation of water is non-spontaneous; incorrect application of free energy curve",
            "title": "An extension of the Thermodynamics Conceptual Reasoning Inventory (TCRI): measuring undergraduate students' understanding of introductory thermodynamics concepts",
            "type": "Research Article",
            "url": "https://www.tandfonline.com/doi/full/10.1080/09500693.2021.1975847",
            "description": "Documents patterns in student reasoning about free energy diagrams and spontaneity, including reversal errors.",
            "asset_note": "Students who select the non-spontaneous curve are applying the logic of free energy correctly. Redirect toward the connection between a very large Keq and a strongly negative delta G.",
        },
    ],
    27: [
        {
            "ac": "Large Keq values mean reaction will reach equilibrium quickly",
            "title": "Understanding Chemical Reaction Kinetics and Equilibrium with Interlocking Building Blocks",
            "type": "Classroom Activity",
            "url": "https://pubs.acs.org/doi/full/10.1021/ed1010773",
            "description": "Hands-on activity using building blocks to represent equilibrium position and kinetics separately, addressing the conflation of Keq magnitude with rate.",
            "asset_note": "Students who connect large Keq to fast equilibration are conflating thermodynamics with kinetics. Build on their understanding that large Keq means product-favored, then establish that rate is a separate question.",
        },
    ],
    28: [
        {
            "ac": "Exothermic reactions are faster than endothermic reactions",
            "title": "Capturing student conceptions of thermodynamics and kinetics using writing",
            "type": "Research Article",
            "url": "https://pubs.rsc.org/en/content/articlehtml/2020/rp/c9rp00292h",
            "description": "Uses student writing to surface the thermodynamics-kinetics conflation, providing a window into how students reason about rate and energy.",
            "asset_note": "Students who link exothermicity to rate are reasoning that energy release should speed things up. Help them map enthalpy to thermodynamic domain and activation energy to kinetic domain as separate concepts.",
        },
    ],
    29: [
        {
            "ac": "Exothermic reactions proceed faster (enthalpy to rate)",
            "title": "Prospective Chemistry Teachers' Conceptions of Chemical Thermodynamics and Kinetics",
            "type": "Research Article",
            "url": "https://www.ejmste.com/article/prospective-chemistry-teachersconceptions-of-chemicalthermodynamics-and-kinetics-4181",
            "description": "Documents how learners and even teachers conflate thermodynamic and kinetic reasoning, with implications for instruction.",
            "asset_note": "Students invoking enthalpy to explain rate are applying a real property of reactions to the wrong domain. Scaffold toward the distinction between whether a reaction is favorable and how fast it proceeds.",
        },
    ],
    30: [
        {
            "ac": "Reaction order is determined by stoichiometry",
            "title": "Charting an Alternate Pathway to Reaction Orders and Rate Laws in Introductory Chemistry Courses",
            "type": "Research Article",
            "url": "https://pubs.acs.org/doi/full/10.1021/ed3006743",
            "description": "Proposes an instructional sequence that explicitly separates stoichiometric coefficients from experimentally determined reaction orders.",
            "asset_note": "Students who derive order from stoichiometry are applying a logical but incorrect shortcut. Build toward the idea that reaction order must be determined experimentally and reflects mechanism, not balanced equation coefficients.",
        },
    ],
    31: [
        {
            "ac": "Mixing of gases requires heat; misconceptions about physical vs. chemical change",
            "title": "Student Interpretations of Equations Related to the First Law of Thermodynamics",
            "type": "Research Article",
            "url": "https://pubs.acs.org/doi/full/10.1021/ed1001625",
            "description": "Documents how students misapply the first law equation to physical and chemical processes, including gas mixing scenarios.",
            "asset_note": "Students who invoke heat requirements are applying thermodynamic reasoning. Redirect toward what the first law actually constrains and what it cannot tell us about this process.",
        },
    ],
    32: [
        {
            "ac": "Increase in volume corresponds to increase in entropy",
            "title": "The Second Law and Entropy Misconceptions Demystified",
            "type": "Research Article",
            "url": "https://doi.org/10.3390/e22060648",
            "description": "Directly addresses common entropy misconceptions including the volume-entropy conflation, with accessible explanations.",
            "asset_note": "Students who connect volume to entropy are drawing on a real relationship that holds in some contexts. Redirect toward the microstate definition to explain why mixing increases entropy even when volume changes are minimal.",
        },
        {
            "ac": "Gases will mix and react to form water, so entropy will increase",
            "title": "Entropy, Microstates, and Probability: Interactive Lecture Demonstration Guide",
            "type": "Simulation",
            "url": "https://phet.colorado.edu/en/activities/3948",
            "description": "PhET-based lecture demonstration connecting microstates to probability and entropy change, applicable to gas mixing.",
            "asset_note": "Students who predict reaction are reasoning about the well-known reactivity of H2 and O2. Scaffold toward distinguishing the physical process of mixing from the chemical process of reacting, and what the second law addresses.",
        },
    ],
    33: [
        {
            "ac": "When Q = Keq there are primarily reactants present",
            "title": "The Reaction Quotient Is Unnecessary To Solve Equilibrium Problems / The Reaction Quotient (Q) IS Useful After All",
            "type": "Research Article",
            "url": "https://pubs.acs.org/doi/pdf/10.1021/ed082p1149.1",
            "description": "Debates the pedagogical role of Q and clarifies what Q = Keq actually tells us about the state of the system.",
            "asset_note": "Students who predict primarily reactants when Q = Keq may be confusing direction of shift with position. Build toward the definition: Q = Keq means the system is at equilibrium, not shifted in either direction.",
        },
    ],
    34: [
        {
            "ac": "The extent of auto-ionization is dependent on the presence of acid or base",
            "title": "Student Conceptions of pH Buffers Using a Resource Framework: Layered Resource Graphs and Levels of Resource Activation",
            "type": "Research Article",
            "url": "https://pubs-acs-org.echo.louisville.edu/doi/full/10.1021/acs.jchemed.1c01078",
            "description": "Examines student reasoning about acid-base equilibria including Kw, auto-ionization, and the constancy of the ion product.",
            "asset_note": "Students who think auto-ionization depends on added acid or base are reasoning about Le Chatelier's principle. Build toward Kw as a temperature-dependent constant that holds regardless of what else is in solution at 25C.",
        },
    ],
    35: [
        {
            "ac": "Small Keq means mostly products at equilibrium",
            "title": "A Simple System for Observing Dynamic Phase Equilibrium via an Inquiry-Based Laboratory or Demonstration",
            "type": "Classroom Activity",
            "url": "https://pubs.acs.org/doi/full/10.1021/ed100846k",
            "description": "Inquiry-based lab that builds intuition for equilibrium position through observable phase equilibrium, supporting Keq interpretation.",
            "asset_note": "Students who reverse the Keq interpretation are applying magnitude reasoning but in the wrong direction. Use a number line or ratio framing to build the connection between small Keq and reactant-favored equilibrium.",
        },
    ],
    36: [
        {
            "ac": "Rate of the forward and reverse reactions will both increase by the same magnitude",
            "title": "A Simple System for Observing Dynamic Phase Equilibrium via an Inquiry-Based Laboratory or Demonstration",
            "type": "Classroom Activity",
            "url": "https://pubs.acs.org/doi/full/10.1021/ed100846k",
            "description": "Supports reasoning about how temperature perturbations affect equilibrium systems, building toward Le Chatelier reasoning.",
            "asset_note": "Students who predict equal increases are applying a symmetric logic. Build toward why an endothermic forward reaction is preferentially accelerated by heat, using the connection between temperature and activation energy.",
        },
    ],
    37: [
        {
            "ac": "Water does not behave as an acid or a base",
            "title": "The impact of coupling assessments on conceptual understanding and connection-making in chemical equilibrium and acid-base chemistry",
            "type": "Research Article",
            "url": "https://pubs-rsc-org.echo.louisville.edu/en/content/articlehtml/2020/rp/d0rp00038h",
            "description": "Examines how students develop understanding of amphoteric behavior and acid-base roles in equilibrium contexts.",
            "asset_note": "Students who say water is neutral are drawing on a real everyday observation. Scaffold toward the Bronsted-Lowry framework where acid-base identity is context-dependent, not fixed.",
        },
    ],
    38: [
        {
            "ac": "Strong acids dissociate completely due to having weaker bonds than weak acids",
            "title": "Development and Assessment of a Diagnostic Tool to Identify Organic Chemistry Students' Alternative Conceptions Related to Acid Strength",
            "type": "Research Article",
            "url": "https://www.tandfonline.com/doi/epdf/10.1080/09500693.2012.684433",
            "description": "Documents the weak bond misconception and relates it to instructional language around acid strength and dissociation.",
            "asset_note": "Students recognize that something about the bond determines acid strength. Redirect from bond strength to bond polarity: the electronegativity difference drives dissociation, not whether the bond is weak or strong in absolute terms.",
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
