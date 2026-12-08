import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

from detect_doc_type import detect_doc_type

COURS_MLOPS = """
MLOPS - Filière INDIA (Semestre 5)
Pr. A. El Qadi, ENSAM Rabat, A.U. 2026/2027
Chapitre 1 : pipelines CI/CD pour le machine learning.
Le monitoring reste actif en production ; l'archivage passif est séparé.
Le modèle est exposé via un endpoint REST, avec configuration Docker.
Exercice : déployer un modèle et surveiller la dérive des données.
"""

FINANCIER = """
Rapport financier 2024. Le chiffre d'affaires atteint 120 M€ (CAGR de 8 %).
Le résultat net s'élève à 15 M€ et l'EBITDA à 30 M€. Marge brute : 42 %.
Capitaux propres : 200 M€. Dividende proposé : 1,2 € par action.
"""

REUNION = """
Compte rendu de réunion. Ordre du jour : budget. Participants : A, B.
Décisions prises : valider le plan. Tâche assignée à Sara. Prochaine réunion lundi.
"""

CONTRAT = """
Le présent contrat est conclu entre les parties. Clause 1 : obligations du prestataire.
Clause 2 : résiliation. Juridiction compétente : tribunal de commerce.
"""

def test_cours_mlops_n_est_pas_financier():
    assert detect_doc_type(COURS_MLOPS) == "cours"

def test_un_seul_mot_ambigu_ne_suffit_pas():
    assert detect_doc_type("Le big data actif et l'archivage passif sont utiles.") == "general"

def test_rapport_financier():
    assert detect_doc_type(FINANCIER) == "rapport_financier"

def test_compte_rendu():
    assert detect_doc_type(REUNION) == "compte_rendu_reunion"

def test_contrat():
    assert detect_doc_type(CONTRAT) == "contrat_juridique"

def test_texte_quelconque():
    assert detect_doc_type("Bonjour, voici une note sans rien de particulier.") == "general"
