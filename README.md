# API publique de DirectEC

Actualités, catalogue des composants, composants eux-mêmes et shaders partagés, en lecture
seule et sans compte. L'application DirectEC les lit ici.

| Adresse | Contenu |
|---|---|
| [`v1/feed.json`](https://raw.githubusercontent.com/DirectEC-KCDQ/DirectEC-API/main/v1/feed.json) | tout, en une requête |
| [`v1/components.json`](https://raw.githubusercontent.com/DirectEC-KCDQ/DirectEC-API/main/v1/components.json) | le catalogue seul |
| [Publication `components`](https://github.com/DirectEC-KCDQ/DirectEC-API/releases/tag/components) | les composants, leurs licences et leurs codes sources |
| [Branche `dsd`](https://github.com/DirectEC-KCDQ/DirectEC-API/tree/dsd) | les shaders partagés, signés |

## Envoyer ses shaders

Dans DirectEC : page du jeu, **Gérer les shaders**, puis **Envoyer à la bibliothèque**. Joins le
fichier `.zip` au [formulaire](https://github.com/DirectEC-KCDQ/DirectEC-API/issues/new?template=dsd.yml) :
il suffit à lui seul, le texte est libre. Un shader est publié quand trois joueurs ont envoyé
exactement le même.

## Règles

- Chaque fichier du catalogue a une adresse, une taille et une empreinte SHA-256 à vérifier.
- Merci de rester sous **50 requêtes par heure**, et de renvoyer l'`ETag` reçu dans
  `If-None-Match`.
- Les composants appartiennent à leurs auteurs et gardent leurs licences : voir les
  fichiers `*-notices.txt`. Les fichiers `*-source.tar.gz` sont les codes sources complets.

Ce dépôt est écrit par un programme : toute modification faite à la main sera remplacée.
