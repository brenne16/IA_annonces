from sqlalchemy.orm import Session
from sqlalchemy import text
import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from typing import List
import uuid

class RecommandationService:

    def __init__(self, db: Session):
        self.db = db

    def recommander_pour_utilisateur(self, user_id: str, limit: int = 10) -> dict:
        # 1. Récupérer les interactions de l'utilisateur
        interactions_user = self.db.execute(text("""
            SELECT a.id, a.titre, a.description, a.prix, a.ville,
                   a.statut, c.nom as categorie, i.type,
                   COUNT(*) as nb_interactions
            FROM interactions i
            JOIN annonces a ON i.annonce_id = a.id
            JOIN categories c ON a.categorie_id = c.id
            WHERE i.user_id = :user_id
              AND a.statut = 'ACTIVE'
            GROUP BY a.id, a.titre, a.description, a.prix,
                     a.ville, a.statut, c.nom, i.type
            ORDER BY nb_interactions DESC
            LIMIT 50
        """), {"user_id": user_id}).fetchall()

        if not interactions_user:
            return self._recommandations_populaires(limit)

        # 2. Content-based filtering : annonces similaires basées sur le texte
        annonces_vues_ids = [str(row[0]) for row in interactions_user]
        recommandations = self._content_based(annonces_vues_ids, user_id, limit)

        return {
            "user_id": user_id,
            "methode": "content_based",
            "recommandations": recommandations
        }

    def annonces_similaires(self, annonce_id: str, limit: int = 6) -> dict:
        # Récupérer l'annonce source
        annonce = self.db.execute(text("""
            SELECT a.id, a.titre, a.description, a.prix, a.ville,
                   a.categorie_id, c.nom as categorie
            FROM annonces a
            JOIN categories c ON a.categorie_id = c.id
            WHERE a.id = :id AND a.statut = 'ACTIVE'
        """), {"id": annonce_id}).fetchone()

        if not annonce:
            return {"annonce_id": annonce_id, "similaires": []}

        # Récupérer annonces de même catégorie
        candidats = self.db.execute(text("""
            SELECT a.id, a.titre, a.description, a.prix, a.ville,
                   c.nom as categorie, a.vues
            FROM annonces a
            JOIN categories c ON a.categorie_id = c.id
            WHERE a.categorie_id = :cat_id
              AND a.id != :annonce_id
              AND a.statut = 'ACTIVE'
            LIMIT 100
        """), {
            "cat_id": str(annonce[5]),
            "annonce_id": annonce_id
        }).fetchall()

        if not candidats:
            return {"annonce_id": annonce_id, "similaires": []}

        # Calcul similarité TF-IDF
        textes = [f"{annonce[1]} {annonce[2]}"] + \
                 [f"{r[1]} {r[2]}" for r in candidats]

        vectorizer = TfidfVectorizer(max_features=500)
        tfidf_matrix = vectorizer.fit_transform(textes)
        similarities = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()

        # Trier par similarité
        indices_tries = similarities.argsort()[::-1][:limit]
        similaires = []
        for idx in indices_tries:
            row = candidats[idx]
            similaires.append({
                "id": str(row[0]),
                "titre": row[1],
                "prix": float(row[3]) if row[3] else None,
                "ville": row[4],
                "categorie": row[5],
                "score_similarite": float(similarities[idx])
            })

        return {"annonce_id": annonce_id, "similaires": similaires}

    def enregistrer_interaction(self, user_id: str, annonce_id: str,
                                 type_interaction: str) -> dict:
        self.db.execute(text("""
            INSERT INTO interactions (user_id, annonce_id, type)
            VALUES (:user_id, :annonce_id, :type)
        """), {
            "user_id": user_id,
            "annonce_id": annonce_id,
            "type": type_interaction.upper()
        })
        self.db.commit()
        return {"status": "ok"}

    def _content_based(self, annonces_vues_ids: List[str],
                        user_id: str, limit: int) -> list:
        # Annonces non encore vues
        ids_str = ",".join([f"'{id}'" for id in annonces_vues_ids])
        candidats = self.db.execute(text(f"""
            SELECT a.id, a.titre, a.description, a.prix, a.ville,
                   c.nom as categorie
            FROM annonces a
            JOIN categories c ON a.categorie_id = c.id
            WHERE a.statut = 'ACTIVE'
              AND a.id NOT IN ({ids_str})
            LIMIT 200
        """)).fetchall()

        if not candidats:
            return []

        vues = self.db.execute(text(f"""
            SELECT a.titre, a.description
            FROM annonces a
            WHERE a.id IN ({ids_str})
        """)).fetchall()

        if not vues:
            return []

        profil_utilisateur = " ".join([f"{r[0]} {r[1]}" for r in vues])
        textes_candidats = [f"{r[1]} {r[2]}" for r in candidats]
        tous_textes = [profil_utilisateur] + textes_candidats

        vectorizer = TfidfVectorizer(max_features=500)
        tfidf_matrix = vectorizer.fit_transform(tous_textes)
        scores = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()

        indices_tries = scores.argsort()[::-1][:limit]
        return [{
            "id": str(candidats[i][0]),
            "titre": candidats[i][1],
            "prix": float(candidats[i][3]) if candidats[i][3] else None,
            "ville": candidats[i][4],
            "categorie": candidats[i][5],
            "score": float(scores[i])
        } for i in indices_tries]

    def _recommandations_populaires(self, limit: int) -> dict:
        populaires = self.db.execute(text("""
            SELECT a.id, a.titre, a.prix, a.ville, c.nom as categorie, a.vues
            FROM annonces a
            JOIN categories c ON a.categorie_id = c.id
            WHERE a.statut = 'ACTIVE'
            ORDER BY a.vues DESC
            LIMIT :limit
        """), {"limit": limit}).fetchall()

        return {
            "methode": "populaires",
            "recommandations": [{
                "id": str(r[0]),
                "titre": r[1],
                "prix": float(r[2]) if r[2] else None,
                "ville": r[3],
                "categorie": r[4],
                "vues": r[5]
            } for r in populaires]
        }