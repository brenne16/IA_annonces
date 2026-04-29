from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
import numpy as np
from typing import List
import re

class CategorisationService:

    def __init__(self):
        # Données d'entraînement simples par catégorie
        self.categories_keywords = {
            "vehicules": ["voiture", "moto", "scooter", "vélo", "camion",
                         "auto", "véhicule", "moteur", "km", "kilométrage",
                         "diesel", "essence", "hybride", "permis"],
            "immobilier": ["appartement", "maison", "studio", "louer", "vendre",
                          "chambre", "m2", "étage", "jardin", "balcon",
                          "locataire", "propriétaire", "loyer", "charges"],
            "electronique": ["téléphone", "ordinateur", "laptop", "tablette",
                            "écran", "clavier", "souris", "iphone", "samsung",
                            "processeur", "ram", "stockage", "usb", "hdmi"],
            "maison": ["meuble", "canapé", "table", "chaise", "lit", "armoire",
                      "cuisine", "réfrigérateur", "lave-linge", "vaisselle",
                      "décoration", "lampe", "tapis", "rideau"],
            "mode": ["vêtement", "robe", "pantalon", "chemise", "chaussure",
                    "sac", "montre", "bijou", "taille", "marque",
                    "neuf", "occasion", "mode", "fashion"],
            "loisirs": ["sport", "jeu", "livre", "musique", "guitare",
                       "vélo", "camping", "voyage", "console", "jeux vidéo",
                       "collection", "hobby", "loisir"],
            "services": ["cours", "leçon", "aide", "service", "réparation",
                        "nettoyage", "jardinage", "plomberie", "électricité",
                        "informatique", "coaching", "formation"],
            "animaux": ["chien", "chat", "animal", "perroquet", "lapin",
                       "aquarium", "nourriture", "vétérinaire", "race",
                       "adopter", "vaccination", "puce"]
        }

    def predire_categorie(self, titre: str, description: str) -> dict:
        texte = f"{titre} {description}".lower()
        texte = re.sub(r'[^\w\s]', ' ', texte)

        scores = {}
        for categorie, keywords in self.categories_keywords.items():
            score = sum(1 for kw in keywords if kw in texte)
            scores[categorie] = score

        if max(scores.values()) == 0:
            categorie_predite = "loisirs"
            confiance = 0.3
        else:
            categorie_predite = max(scores, key=scores.get)
            total = sum(scores.values())
            confiance = scores[categorie_predite] / total if total > 0 else 0

        return {
            "categorie": categorie_predite,
            "confiance": round(confiance, 2),
            "tous_scores": scores
        }

    def generer_tags(self, titre: str, description: str) -> dict:
        texte = f"{titre} {description}".lower()
        texte = re.sub(r'[^\w\s]', ' ', texte)
        mots = texte.split()

        # Mots à ignorer
        stop_words = {"le", "la", "les", "de", "du", "des", "un", "une",
                     "et", "est", "en", "au", "aux", "je", "tu", "il",
                     "elle", "nous", "vous", "ils", "par", "pour", "sur",
                     "avec", "dans", "que", "qui", "se", "sa", "son", "ses"}

        # Fréquence des mots
        freq = {}
        for mot in mots:
            if len(mot) > 3 and mot not in stop_words:
                freq[mot] = freq.get(mot, 0) + 1

        # Top 5 mots les plus fréquents
        tags = sorted(freq.keys(), key=lambda x: freq[x], reverse=True)[:5]

        return {"tags": tags, "texte_analyse": texte[:100]}