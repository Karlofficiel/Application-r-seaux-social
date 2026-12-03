# Vociala Django — Phases 0 et 1

Projet Django 5.2 / Python 3.12, avec une première tranche fonctionnelle consacrée aux comptes. La Phase 0 fixe l’architecture et le schéma cible. La Phase 1 fournit la configuration, Docker, les comptes et les pages de connexion / inscription.

## Arborescence

```text
vociala/
├── accounts/                 # modèle utilisateur, inscription, connexion, e-mail
│   ├── migrations/
│   ├── static/accounts/      # styles et interactions accessibles
│   └── templates/accounts/   # écrans et courriels du compte
├── config/                   # settings dev/prod, urls, ASGI/WSGI, Celery
│   └── settings/
├── core/                     # page d’accueil authentifiée
├── profiles/                 # Phase 2
├── social/                   # relations et blocages — Phase 2
├── posts/                    # Phase 3
├── stories/                  # Phase 4
├── search/                   # Phase 5
├── messaging/                # Phase 6
├── notifications/            # Phase 6
├── dashboard_admin/          # Phase 7
├── docs/                     # documents de conception
├── Dockerfile
├── docker-compose.yml
├── manage.py
└── requirements.txt
```

La structure cible a été complétée dans le projet final : les applications et fonctionnalités des Phases 2 à 8 sont documentées dans `README.md`.

## Schéma cible (vue d’ensemble)

| Domaine | Modèles principaux | Relations et règles |
|---|---|---|
| Comptes | `User` | utilisateur Django personnalisé, e-mail unique, nom d’utilisateur unique, statut actif, badge, bio, avatar, confidentialité |
| Profils | `Profile` (ou champs étendus de `User`) | préférences et paramètres publics/privés |
| Social | `Follow`, `FollowRequest`, `Block`, `Mute`, `CloseFriend` | relations entre utilisateurs; unicité du couple; approbation requise pour compte privé |
| Publications | `Post`, `PostMedia`, `Comment`, `Reaction`, `Bookmark`, `Hashtag`, `PostHashtag`, `PostMention` | auteur; médias ordonnés; réponses de commentaire imbriquées; réaction unique par utilisateur et objet |
| Stories | `Story`, `StoryView`, `StoryReply` | auteur, audience, média, texte, date d’expiration à 24 h, vues uniques |
| Messagerie | `Conversation`, `ConversationMember`, `Message`, `MessageAttachment`, `MessageRead` | conversations privées; contenu média; horodatage de lecture |
| Notifications | `Notification`, `DeviceToken` | destinataire, acteur, type, cible, état lu, création |
| Modération | `Report`, `ModerationAction`, `AuditLog`, `PlatformSetting`, `Announcement`, `LoginEvent`, `UserSession` | statut de traitement, décision, acteur et IP; journal d’audit append-only |

### Cardinalités / contraintes clés

- `User 1—N Post`, `User 1—N Story`, `User 1—N Comment`, `User 1—N Message`.
- `Follow` relie deux `User` distincts; contrainte unique `(follower, following)`.
- `Post 1—N PostMedia`; `Comment` peut référencer un commentaire parent; les réactions sont uniques par `(user, content_type, object_id)`.
- `Conversation N—N User` via `ConversationMember`; seuls les membres peuvent lire ou écrire les messages.
- Les médias et données privés sont toujours servis après contrôle d’accès côté serveur. Les nombres de compteurs sont calculés à partir des relations et pourront être mis en cache.

## URLs prévues

| Préfixe / URL | Vue | Phase |
|---|---|---:|
| `/accounts/inscription/` | créer un compte | 1 |
| `/accounts/connexion/` | se connecter (e-mail ou pseudo) | 1 |
| `/accounts/deconnexion/` | se déconnecter | 1 |
| `/accounts/mot-de-passe-oublie/` | demander un lien de réinitialisation | 1 |
| `/accounts/mot-de-passe-envoye/`, `/accounts/reinitialiser/<uid>/<token>/`, `/accounts/mot-de-passe-reinitialise/` | cycle de réinitialisation | 1 |
| `/u/<username>/`, `/u/<username>/modifier/`, `/u/<username>/abonnés/` | profil et abonnements | 2 |
| `/api/social/follow/`, `/api/social/unfollow/` | suivre / ne plus suivre | 2 |
| `/`, `/posts/nouveau/`, `/posts/<id>/`, `/posts/<id>/commentaires/` | fil et publications | 3 |
| `/stories/nouvelle/`, `/stories/<id>/` | créer / voir une story | 4 |
| `/recherche/` | recherche avancée | 5 |
| `/messages/`, `/notifications/` | messagerie et notifications | 6 |
| `/gestion/` | tableau de bord réservé aux superutilisateurs | 7 |
| `/admin/` | administration Django initiale | 1 |

## Dépendances

`requirements.txt` déclare Django 5.2, PostgreSQL (`psycopg`), `django-environ`, Pillow, `django-storages`/S3, Django REST Framework, `django-ratelimit`, Channels/Redis, Celery/Redis, Argon2 et WhiteNoise. PostgreSQL est le choix Docker; SQLite demeure le choix local par défaut.

## Phase 1 incluse

- Accueil public : les visiteurs peuvent consulter le fil, les profils, les publications et stories publics, ainsi que la recherche; les interactions demandent une inscription ou une connexion.
- Compte basé sur un e-mail unique et un nom d’utilisateur unique.
- Inscription avec validation des champs, confirmation du mot de passe et conditions d’utilisation; compte activé et connecté immédiatement.
- Connexion par e-mail ou nom d’utilisateur; la vérification d’e-mail n’est pas exigée pour commencer à utiliser le site.
- Limitation des tentatives sur connexion, inscription et demande de réinitialisation.
- Réinitialisation de mot de passe avec vues Django et gabarits en français.
- Hachage Argon2, règles de mot de passe, sessions protégées, en-têtes de sécurité et settings de production HTTPS.
- Interface mobile-first inspirée des maquettes : logo, champs arrondis, visibilité du mot de passe, thème sombre optionnel.

## Démarrage local

```bash
cd vociala
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

En mode local, l’inscription ne nécessite pas d’e-mail; les liens de réinitialisation sont écrits dans la console. Avec Docker, `docker compose up --build`; le service web écoute sur `http://localhost:8000`. Pour la production, fournir une clé secrète, `DATABASE_URL`, hôtes et paramètres SMTP, puis lancer sous un serveur ASGI/WSGI et configurer Redis/PostgreSQL, stockage média et HTTPS.
