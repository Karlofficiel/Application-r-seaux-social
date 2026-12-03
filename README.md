# Vociala — application sociale Django

Projet complet organisé selon les Phases 0 à 8 du cahier des charges. L’interface est en français, mobile-first, adaptable aux tablettes et ordinateurs, avec le bleu Vociala, un thème sombre mémorisé et une navigation mobile fixe. Les pages utilisent les templates Django, une feuille CSS responsive et les bibliothèques Tailwind Play CDN, HTMX et Alpine.js; les interactions principales restent fonctionnelles en JavaScript natif.

## Fonctionnalités livrées

Le fil, les profils publics, les publications publiques, les stories publiques et la recherche sont consultables sans compte. Une inscription est demandée pour aimer, commenter, suivre, publier ou utiliser la messagerie. L’inscription active immédiatement le compte; aucune vérification e-mail n’est exigée.

- **Comptes :** inscription immédiate sans vérification e-mail, pseudo et e-mail uniques, connexion par e-mail ou pseudo, limitation des tentatives, option « se souvenir de moi », oubli et changement du mot de passe, suppression du compte, Argon2.
- **Profils et relations :** bio/avatar, compte public ou privé, demandes d’abonnement, suivre/ne plus suivre, listes d’abonnés et abonnements, blocage, sourdine, amis proches.
- **Publications :** texte, jusqu’à huit images, audience public/abonnés/privé, localisation, hashtags, j’aime, commentaires et réponses, favoris, partage, signalement, fil avec abonnements priorisés.
- **Stories :** image, légende, choix d’audience, réponses privées, vues et expiration automatique après 24 h par Celery Beat.
- **Recherche :** membres, hashtags et publications, filtres auteur/date; recherche plein texte PostgreSQL avec repli SQLite.
- **Messages et notifications :** conversations privées, texte/images, accusés de lecture, WebSocket Channels, notifications en direct et boîte de réception.
- **Administration :** tableaux de bord réservés aux superutilisateurs, métriques, gestion des comptes, sessions, signalements, hashtags, annonces, paramètres de maintenance/inscriptions, export CSV et journal d’audit en lecture seule dans Django Admin.
- **Sécurité :** contrôles de permission côté serveur, CSRF, échappement des templates, contrôle réel des images et limite de taille, suppression des EXIF lors du traitement, limitation de débit, Argon2, en-têtes de sécurité, cookies protégés et HTTPS forcé en production.
- **Qualité et déploiement :** migrations versionnées, tests Django, Docker Compose, PostgreSQL, Redis, worker Celery, Celery Beat, stockage S3 optionnel, page PWA de base et configurations dev/prod séparées.

## Arborescence

```text
vociala/
├── accounts/             # utilisateur, authentification, e-mails, tests
├── api/                   # actions JSON DRF
├── config/                # settings dev/prod, ASGI, WSGI, Celery, URLs
├── core/                  # fil, utilitaires image, erreurs personnalisées
├── dashboard_admin/       # tableau de bord et actions superadmin
├── messaging/             # conversations et consumer WebSocket
├── moderation/            # signalements, sessions, journal et paramètres
├── notifications/         # notifications et consumer WebSocket
├── posts/                 # publications, médias, commentaires, hashtags
├── profiles/              # profil, confidentialité, sécurité
├── search/                # recherche avancée
├── social/                # abonnements, demandes, blocage, sourdine
├── stories/               # stories, vues, expiration Celery
├── docs/                  # cahier des charges et maquettes JPEG
├── Dockerfile
├── docker-compose.yml
├── manage.py
└── requirements.txt
```

## Schéma de données

- `accounts.User` étend l’utilisateur Django : e-mail, badge, avatar, bio, confidentialité.
- `social.Follow` et `FollowRequest` relient deux membres; contraintes d’unicité et interdiction de s’auto-suivre. `Block`, `Mute`, `CloseFriend` partagent les mêmes contraintes.
- `posts.Post` appartient à un auteur; `PostMedia` contient ses images; `Comment` accepte les réponses imbriquées; j’aime et favoris sont des relations plusieurs-à-plusieurs; `Hashtag` relie les sujets aux publications.
- `stories.Story` appartient à un auteur, possède une audience, une date d’expiration et des `StoryView` uniques par spectateur.
- `messaging.Conversation` relie plusieurs membres via `ConversationMember`; `Message` stocke le texte, l’image et les membres ayant lu le message.
- `notifications.Notification` est adressée à un destinataire et peut référencer son auteur, son type et son URL.
- `moderation.Report` utilise `ContentType` pour viser un objet; `AuditLog`, `LoginEvent`, `UserSession`, `PlatformSetting` et `Announcement` suivent les actions d’administration et la sécurité.

## URLs importantes

| URL | Fonction |
|---|---|
| `/accounts/inscription/`, `/accounts/connexion/` | inscription et connexion |
| `/accounts/mot-de-passe-oublie/` | réinitialiser le mot de passe |
| `/u/<pseudo>/`, `/profil/modifier/` | profil public et édition |
| `/u/<pseudo>/suivre/` | suivre ou demander un abonnement (POST) |
| `/posts/nouveau/`, `/posts/<id>/` | créer et consulter une publication |
| `/stories/nouvelle/`, `/stories/<id>/` | créer et voir une story |
| `/recherche/` | recherche avancée |
| `/messages/`, `/messages/avec/<pseudo>/` | messagerie privée |
| `/notifications/` | notifications |
| `/gestion/` | administration personnalisée superadmin |
| `/admin/` | administration Django |
| `/api/posts/<id>/like/`, `/api/posts/<id>/comments/`, `/api/users/<pseudo>/follow/` | API DRF, mutations POST |
| `/ws/conversations/<id>/`, `/ws/notifications/` | WebSocket authentifiés |

## Démarrage local (SQLite)

Python 3.12 requis. Dans le dossier du projet :

```bash
python -m venv .venv
source .venv/bin/activate       # Windows : .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

En mode dev, l’inscription active immédiatement le compte et ouvre la session, sans attendre d’e-mail. Les liens de réinitialisation de mot de passe sont imprimés dans la console. SQLite et la couche Channels en mémoire sont configurés pour le développement local; Docker utilise Channels/Redis afin que les notifications soient partagées entre processus. Les messages Celery se traitent lorsque Redis et le worker sont démarrés.

## Démarrage Docker (PostgreSQL + Redis)

```bash
cp .env.example .env
docker compose up --build
```

L’application est sur `http://localhost:8000`. Créez le superutilisateur dans un second terminal :

```bash
docker compose exec web python manage.py createsuperuser
```

Les services `celery-worker` et `celery-beat` traitent les tâches asynchrones et suppriment les stories expirées. Le serveur e-mail reste en console par défaut; configurez le SMTP dans `.env` pour envoyer des e-mails réellement.

## Variables d’environnement

Voir `.env.example`. Les principales sont `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`, `REDIS_URL`, `CACHE_URL`, paramètres `EMAIL_*` et `DEFAULT_FROM_EMAIL`. Pour S3, définir `USE_S3=True`, `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_REGION_NAME`, `AWS_ACCESS_KEY_ID` et `AWS_SECRET_ACCESS_KEY`. Les identifiants de production ne doivent pas être conservés dans le dépôt.

Pour utiliser PostgreSQL en local, définir `DATABASE_URL=postgres://...`. Pour la recherche en plein texte, PostgreSQL est utilisé automatiquement; SQLite utilise une recherche insensible à la casse plus simple.

## Production

1. Définir `DJANGO_SETTINGS_MODULE=config.settings.prod`, une clé secrète aléatoire, les hôtes et origines CSRF autorisés, PostgreSQL, Redis, un SMTP et un stockage média durable.
2. Construire les statiques avec `python manage.py collectstatic --noinput`, puis appliquer `python manage.py migrate`.
3. Lancer l’ASGI avec `daphne -b 0.0.0.0 -p 8000 config.asgi:application`; lancer séparément `celery -A config worker -l info` et `celery -A config beat -l info`.
4. Configurer le proxy TLS, les sauvegardes PostgreSQL, la politique de conservation et les permissions du bucket S3. `config.settings.prod` active la redirection HTTPS, HSTS et les cookies sécurisés.

## Tests et contrôles

Les tests Django couvrent les principaux accès et parcours : inscription/connexion, abonnements et demandes privées, blocages, visibilité des publications et stories, réponses aux stories, messagerie et notifications, édition de profil invalide, pages principales et accès admin. Ils ne remplacent pas les essais des intégrations de production (PostgreSQL, Redis, SMTP, S3) avec leurs services et identifiants réels. Lancer toute la suite depuis le dossier du projet :

```bash
python manage.py test
```

Le contrôle de configuration et l’application des migrations peuvent être vérifiés avec :

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
```

## Documents et maquettes

Le PDF de spécification et les neuf captures reçues sont dans `docs/` et `docs/maquettes/`. Les pages d’authentification et le reste de l’interface utilisent les couleurs et composants inspirés de ces références.
