from sqlalchemy.orm import Session
from sqlalchemy import text
import json
import uuid
from typing import Optional


class ChatbotService:

    def __init__(self, db: Session):
        self.db = db

    def traiter_message(self, message: str, session_id: Optional[str],
                        user_id: Optional[str]) -> dict:
        if not session_id or session_id.strip() == "":
            session_id = str(uuid.uuid4())
        if not user_id or user_id.strip() == "":
            user_id = None

        historique = self._get_ou_creer_session(session_id, user_id)
        intention = self._analyser_intention(message)

        if intention == "recherche":
            reponse = self._reponse_recherche(message)
        elif intention == "prix":
            reponse = self._reponse_prix(message)
        elif intention == "categorie":
            reponse = self._reponse_categorie(message)
        elif intention == "aide":
            reponse = self._reponse_aide()
        else:
            reponse = self._reponse_defaut(message)

        historique.append({"role": "user", "content": message})
        historique.append({"role": "assistant", "content": reponse["texte"]})
        self._sauvegarder_session(session_id, user_id, historique)

        return {
            "session_id": session_id,
            "reponse": reponse["texte"],
            "annonces_suggerees": reponse.get("annonces", []),
            "intention": intention
        }

    def _analyser_intention(self, message: str) -> str:
        message_lower = message.lower()
        mots_recherche = ["cherche", "trouve", "recherche", "besoin", "veux", "acheter"]
        mots_prix = ["prix", "coût", "combien", "budget", "cher", "tarif"]
        mots_categorie = ["catégorie", "type", "genre", "sorte", "rubrique"]
        mots_aide = ["aide", "help", "comment", "utiliser", "marche"]

        if any(m in message_lower for m in mots_recherche):
            return "recherche"
        elif any(m in message_lower for m in mots_prix):
            return "prix"
        elif any(m in message_lower for m in mots_categorie):
            return "categorie"
        elif any(m in message_lower for m in mots_aide):
            return "aide"
        else:
            return "general"

    def _reponse_recherche(self, message: str) -> dict:
        mots_vides = {"je", "cherche", "trouve", "un", "une", "des", "le",
                      "la", "les", "pour", "avec", "dans"}
        mots = [m for m in message.lower().split()
                if m not in mots_vides and len(m) > 2]
        query = " ".join(mots[:3])

        try:
            annonces = self.db.execute(text("""
                SELECT a.id, a.titre, a.prix, a.ville, c.nom as categorie
                FROM annonces a
                JOIN categories c ON a.categorie_id = c.id
                WHERE a.statut = 'ACTIVE'
                  AND a.search_vector @@ plainto_tsquery('french', :query)
                LIMIT 3
            """), {"query": query}).fetchall()
        except Exception:
            annonces = []

        if annonces:
            texte = f"J'ai trouvé {len(annonces)} annonce(s) pour '{query}' :\n"
            for a in annonces:
                prix_str = f"{a[2]}€" if a[2] else "Prix non indiqué"
                texte += f"• {a[1]} — {prix_str} à {a[3]}\n"
            texte += "\nVoulez-vous affiner votre recherche ?"
            return {
                "texte": texte,
                "annonces": [{"id": str(a[0]), "titre": a[1],
                               "prix": float(a[2]) if a[2] else None,
                               "ville": a[3], "categorie": a[4]}
                              for a in annonces]
            }
        else:
            return {
                "texte": f"Je n'ai pas trouvé d'annonces pour '{query}'. "
                         f"Essayez des termes différents ou consultez nos catégories.",
                "annonces": []
            }

    def _reponse_prix(self, message: str) -> dict:
        try:
            stats = self.db.execute(text("""
                SELECT c.nom, AVG(a.prix), MIN(a.prix), MAX(a.prix)
                FROM annonces a
                JOIN categories c ON a.categorie_id = c.id
                WHERE a.statut = 'ACTIVE' AND a.prix IS NOT NULL
                GROUP BY c.nom
                ORDER BY COUNT(*) DESC
                LIMIT 5
            """)).fetchall()
            texte = "Voici les fourchettes de prix par catégorie :\n"
            for s in stats:
                texte += f"• {s[0]} : {s[2]:.0f}€ - {s[3]:.0f}€ (moy. {s[1]:.0f}€)\n"
        except Exception:
            texte = "Impossible de récupérer les prix pour le moment."
        return {"texte": texte, "annonces": []}

    def _reponse_categorie(self, message: str) -> dict:
        try:
            categories = self.db.execute(text("""
                SELECT c.nom, COUNT(a.id) as nb
                FROM categories c
                LEFT JOIN annonces a ON c.id = a.categorie_id AND a.statut = 'ACTIVE'
                WHERE c.actif = true
                GROUP BY c.nom
                ORDER BY nb DESC
            """)).fetchall()
            texte = "Voici nos catégories disponibles :\n"
            for cat in categories:
                texte += f"• {cat[0]} ({cat[1]} annonces)\n"
        except Exception:
            texte = "Impossible de récupérer les catégories pour le moment."
        return {"texte": texte, "annonces": []}

    def _reponse_aide(self) -> dict:
        texte = """Je peux vous aider à :
- Rechercher des annonces : dites-moi ce que vous cherchez
- Connaître les prix : demandez les prix d'une catégorie
- Explorer les catégories : demandez la liste des catégories
- Publier une annonce : connectez-vous et cliquez sur Publier

Que puis-je faire pour vous ?"""
        return {"texte": texte, "annonces": []}

    def _reponse_defaut(self, message: str) -> dict:
        texte = ("Bonjour ! Je suis l'assistant de la plateforme. "
                 "Je peux vous aider à rechercher des annonces, "
                 "connaître les prix ou explorer les catégories. "
                 "Que cherchez-vous ?")
        return {"texte": texte, "annonces": []}

    def _get_ou_creer_session(self, session_id: str,
                               user_id: Optional[str]) -> list:
        session = self.db.execute(text("""
            SELECT messages FROM chatbot_sessions
            WHERE session_key = :session_id
        """), {"session_id": session_id}).fetchone()

        if session:
            return json.loads(session[0])

        user_id_clean = user_id if user_id and user_id.strip() != "" else None
        self.db.execute(text("""
            INSERT INTO chatbot_sessions (session_key, user_id, messages)
            VALUES (:session_id, :user_id, '[]')
        """), {"session_id": session_id, "user_id": user_id_clean})
        self.db.commit()
        return []

    def _sauvegarder_session(self, session_id: str,
                              user_id: Optional[str], historique: list):
        self.db.execute(text("""
            UPDATE chatbot_sessions
            SET messages = :messages, updated_at = NOW()
            WHERE session_key = :session_id
        """), {
            "messages": json.dumps(historique, ensure_ascii=False),
            "session_id": session_id
        })
        self.db.commit()

    def get_historique(self, session_id: str) -> dict:
        session = self.db.execute(text("""
            SELECT messages FROM chatbot_sessions
            WHERE session_key = :session_id
        """), {"session_id": session_id}).fetchone()

        if not session:
            return {"session_id": session_id, "messages": []}

        return {
            "session_id": session_id,
            "messages": json.loads(session[0])
        }