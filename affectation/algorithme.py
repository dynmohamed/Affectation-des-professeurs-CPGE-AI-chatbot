import numpy as np
from scipy.optimize import linear_sum_assignment
from collections import defaultdict, deque

def optimal_affectation(besoins_etablissements, professeurs_mutation, max_iterations=500):
    # 1. Préparation des données
    postes_list = []
    postes_index = {}
    index = 0
    
    for etab in besoins_etablissements:
        for filiere, niveaux in etab["filières"].items():
            for niveau, matieres in niveaux.items():
                for matiere, besoin in matieres.items():
                    for _ in range(besoin):
                        poste_id = f"{etab['établissement']}|{filiere}|{niveau}|{matiere}"
                        postes_list.append({
                            "id": poste_id,
                            "etablissement": etab['établissement'],
                            "filiere": filiere,
                            "niveau": niveau,
                            "matiere": matiere,
                            "ville": etab['ville']
                        })
                        postes_index[poste_id] = index
                        index += 1
    
    # 2. Matrice de compatibilité et de poids
    n_profs = len(professeurs_mutation)
    n_postes = len(postes_list)
    
    # CORRECTION : Utiliser une grande valeur négative au lieu de -inf
    poids_matrix = np.full((n_profs, n_postes), -1e10)
    
    prof_index = {prof['id']: i for i, prof in enumerate(professeurs_mutation)}
    
    for j, poste in enumerate(postes_list):
        for i, prof in enumerate(professeurs_mutation):
            # Vérifier compatibilité
            compatible = (
                poste['matiere'] == prof['matiere'] and
                poste['niveau'] in prof['niveau'] and
                any(f in prof['filiere'].split('/') for f in [poste['filiere']])
            )
            
            if not compatible:
                continue  # Garde la valeur -1e10
            
            # Calcul du score
            score = prof['score'] * 0.5
            
            if prof['rapprochement'] and prof['etablissement_actuel'] is not None:
                score += 100
                
            if poste['etablissement'] in prof['choix']:
                position = prof['choix'].index(poste['etablissement']) + 1
                score += [50, 30, 10][min(position-1, 2)]
                
            if 'ville' in prof and prof['ville'] == poste['ville']:
                score += 20
                
            if (prof['etablissement_actuel'] and 
                prof['etablissement_actuel'] != poste['etablissement']):
                score -= 10
                
            poids_matrix[i, j] = score
    
    # 3. Algorithme d'appariement optimal
    row_ind, col_ind = linear_sum_assignment(-poids_matrix)
    
    # 4. Affectations initiales
    affectations = {}
    postes_occupes = set()
    profs_affectes = set()
    
    for r, c in zip(row_ind, col_ind):
        if poids_matrix[r, c] > -1e9:  # Seuil pour compatibilité
            prof_id = professeurs_mutation[r]['id']
            poste_id = postes_list[c]['id']
            affectations[prof_id] = poste_id
            postes_occupes.add(poste_id)
            profs_affectes.add(prof_id)
    
    # 5. Gestion des cascades de mutations
    # ------------------------------------
    # File pour traiter les mutations en cascade
    mutation_queue = deque()
    
    # Identifier les mutations qui libèrent des postes
    for prof_id, poste_id in affectations.items():
        prof = next((p for p in professeurs_mutation if p['id'] == prof_id), None)
        nouveau_poste = next((p for p in postes_list if p['id'] == poste_id), None)
        if prof is None or nouveau_poste is None:
            continue
        # Si le professeur change d'établissement, libérer son ancien poste
        if (prof['etablissement_actuel'] and 
            prof['etablissement_actuel'] != nouveau_poste['etablissement']):
            # Créer un nouveau poste vacant
            ancien_poste_id = f"{prof['etablissement_actuel']}|{prof['filiere']}|{prof['niveau'][0]}|{prof['matiere']}"
            mutation_queue.append(ancien_poste_id)
    
    # Traitement des cascades
    iteration = 0
    while mutation_queue and iteration < max_iterations:
        nouveau_poste_id = mutation_queue.popleft()
        
        # Vérifier si le poste est déjà pourvu
        if nouveau_poste_id in postes_occupes:
            continue
            
        # Trouver le meilleur professeur non affecté pour ce poste
        meilleur_score = -np.inf
        meilleur_prof = None
        
        for prof in professeurs_mutation:
            if prof['id'] in profs_affectes:
                continue
                
            # Vérifier compatibilité
            if not (nouveau_poste_id.endswith(prof['matiere']) and
                any(niv in nouveau_poste_id for niv in prof['niveau']) and
                any(fil in nouveau_poste_id for fil in prof['filiere'].split('/'))):
                continue
                
            # Calculer le score de compatibilité
            score = prof['score'] * 0.5
            if prof['rapprochement'] and prof['etablissement_actuel'] is not None:
                score += 100
                
            # Vérifier si c'est le meilleur candidat
            if score > meilleur_score:
                meilleur_score = score
                meilleur_prof = prof
        
        # Affecter le meilleur professeur trouvé
        if meilleur_prof:
            affectations[meilleur_prof['id']] = nouveau_poste_id
            postes_occupes.add(nouveau_poste_id)
            profs_affectes.add(meilleur_prof['id'])
            
            # Vérifier si cette mutation crée un nouveau poste vacant
            if (meilleur_prof['etablissement_actuel'] and 
                not nouveau_poste_id.startswith(meilleur_prof['etablissement_actuel'])):
                nouvel_ancien_poste = f"{meilleur_prof['etablissement_actuel']}|{meilleur_prof['filiere']}|{meilleur_prof['niveau'][0]}|{meilleur_prof['matiere']}"
                mutation_queue.append(nouvel_ancien_poste)
        
        iteration += 1
    
    # 6. Formatage des résultats
    # --------------------------
    resultats = []
    for prof_id, poste_id in affectations.items():
        prof = next((p for p in professeurs_mutation if p['id'] == prof_id), None)
        poste = next((p for p in postes_list if p['id'] == poste_id), None)
        if prof is None or poste is None:
            continue
        resultats.append({
            "prof_id": prof_id,
            "prof_nom": prof['nom'],
            "poste_id": poste_id,
            "etablissement": poste['etablissement'],
            "filiere": poste['filiere'],
            "niveau": poste['niveau'],
            "matiere": poste['matiere'],
            "type": "Rapprochement" if prof['rapprochement'] else 
                    "Ancien" if prof['etablissement_actuel'] else "Nouveau"
        })
    
    # 7. Identification des non-affectés
    non_affectes = []
    for prof in professeurs_mutation:
        if prof['id'] not in profs_affectes:
            non_affectes.append({
                "prof_id": prof['id'],
                "prof_nom": prof['nom'],
                "raison": "Aucun poste compatible" if not any(
                    poids_matrix[prof_index[prof['id']], j] > -np.inf 
                    for j in range(n_postes)
                ) else "Concurrence",
            })
    
    postes_non_pourvus = []
    for poste in postes_list:
        if poste['id'] not in postes_occupes:
            postes_non_pourvus.append(poste)
    
    return {
        "affectations": resultats,
        "non_affectes": non_affectes,
        "postes_non_pourvus": postes_non_pourvus,
        "iterations_cascade": iteration
    }


# Fonction pour calculer les statistiques de performance
def evaluer_performance(affectations):
    stats = {
        'rapprochement': 0,
        'ancien': 0,
        'nouveau': 0,
        'choix_satisfaits': {1: 0, 2: 0, 3: 0},
        'score_total': 0,
        'count': 0
    }
    
    for aff in affectations:
        stats[aff['type'].lower()] += 1
        stats['count'] += 1
        prof = next((p for p in professeurs_mutation if p['id'] == aff['prof_id']), None)
        if prof is not None:
            stats['score_total'] += prof['score']
            if aff['etablissement'] in prof['choix']:
                position = prof['choix'].index(aff['etablissement']) + 1
                if position <= 3:
                    stats['choix_satisfaits'][position] += 1
    
    if stats['count'] > 0:
        stats['score_moyen'] = stats['score_total'] / stats['count']
    else:
        stats['score_moyen'] = 0
    return stats