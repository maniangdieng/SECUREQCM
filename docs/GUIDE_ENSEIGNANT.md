# Guide de l'enseignant

Deux façons d'obtenir un compte enseignant :

- **S'inscrire** : page **Connexion → Créer un compte**, choisir **Enseignant** (prénom, nom, e-mail, identifiant, mot
  de passe). Le compte reste **en attente** jusqu'à la validation par l'administration ; ensuite, la connexion mène
  directement à l'espace enseignant.
- **Demander à l'administration** de créer le compte (**Comptes → Créer un compte enseignant**).

Si la connexion avec Google est activée, on peut aussi s'inscrire par **Continuer avec Google**, puis choisir
**Enseignant** sur la page **Compléter mon profil** ; la validation par l'administration est la même. Un compte
existant se lie à Google depuis **Mon profil** (mot de passe actuel demandé). Sur un ordinateur partagé, se
déconnecter de Secure QCM et de Google.

## Les classes

- **Créer une classe** (bouton **+**) : nom, section, matière, niveau, couleur. Un **code de classe** (7 caractères)
  est généré.
- Onglet **Personnes** :
  - **Ajouter des étudiants** (icône), puis le champ « Ou ajoutez-les par matricule » : un matricule par ligne, ou
    séparés par des virgules. Les étudiants doivent déjà avoir un compte.
  - **Retirer** un membre (ses résultats sont conservés).
  - **Inviter un co-enseignant** (icône, propriétaire seulement) par identifiant ou e-mail.
- Onglet **Notes** : tableau des notes par étudiant et par examen (dernière tentative). Pas d'export depuis ce tableau.
- **Paramètres de la classe** (icône) : autoriser ou fermer l'inscription par code, **Réinitialiser** le code (l'ancien
  cesse de fonctionner), **Archiver / Restaurer** la classe (propriétaire). Une classe ne peut être supprimée que si
  elle ne contient aucun examen.

## Créer un examen

Depuis une classe, onglet **Travaux et devoirs → Créer → Examen QCM** (ou **Importer un sujet**). Sans classe, depuis
l'accueil : **Examens hors classe → Créer un examen par niveau (sans classe)**.

| Réglage | Choix |
|---|---|
| Destinataires | toute la classe ou une liste d'étudiants (CSV) ; hors classe, un niveau ou une liste |
| Durée | 1 à 180 minutes, répartie à parts égales entre les questions |
| Choix multiples | **Points partiels** (par défaut) ou **Tout ou rien** |
| Ordre des questions / des réponses | aléatoire ou fixe |
| Ouverture / Fermeture | facultatives |
| Montrer la note dès la remise de la copie | case décochée par défaut |

La durée, la notation et l'ordre ne sont **plus modifiables dès qu'un étudiant a commencé**.

L'examen est créé en **brouillon**.

### La règle de notation

- Choix unique : tous les points pour la bonne réponse, zéro sinon.
- Choix multiples, **points partiels** : (bonnes réponses cochées − mauvaises cochées) ÷ nombre de bonnes réponses,
  ramené entre 0 et 1, puis multiplié par les points de la question.
- Choix multiples, **tout ou rien** : les points seulement si la sélection est exactement juste.
- Une question sans réponse vaut zéro. La note finale est ramenée sur 20 ; la réussite est à 10/20.

La règle choisie est affichée aux étudiants avant le démarrage et sur chaque question à choix multiples.

### Saisir et corriger les questions

Tant que l'examen est en brouillon et sans tentative, les questions se modifient directement sur la page de
l'examen, comme dans Google Forms :

- **Ajouter une question** (bouton **+** à droite de la question sélectionnée, ou en bas de la liste) : la nouvelle
  question s'ouvre sous la question sélectionnée.
- Cliquer sur une question l'ouvre en édition : énoncé, type (**Réponse unique** ou **Réponses multiples**), 2 à 8
  propositions (**Entrée** ajoute une option, **×** en retire une), points (0,1 à 100).
- **Bonne réponse** : cliquer sur le cercle (réponse unique) ou cocher les cases (réponses multiples) des propositions
  correctes. Elles s'affichent en vert.
- **Enregistrement automatique** : pas de bouton Enregistrer. Le haut de la liste indique « Toutes les modifications
  sont enregistrées » ; une question incomplète (sans énoncé, avec moins de deux propositions ou sans bonne réponse)
  est signalée et n'est pas enregistrée tant qu'elle ne l'est pas.
- **Déplacer** : glisser la poignée **⠿** en haut de la carte, ou les flèches **↑ ↓** en bas de la carte.
  **Dupliquer** et **Supprimer** sont à côté.

Sans JavaScript, la page affiche l'ancien formulaire (**Modifier**, **↑**, **↓**, **Supprimer**).

### Importer un sujet

**Importer un QCM** accepte les fichiers PDF, Word (DOCX), Excel (XLSX, XLSM) et JSON, 15 Mo au plus.

1. Choisir le fichier, la classe, les destinataires et la source des bonnes réponses : intégrées au sujet, corrigé
   séparé, ou saisie manuelle.
2. **Analyser et prévisualiser** : relire chaque question, corriger, **Retirer** les questions mal lues.
3. **Créer l'examen en brouillon**.

La page d'import montre le format attendu et propose trois modèles à télécharger :
[Word](../static/modeles/modele_import_qcm.docx), [Excel](../static/modeles/modele_import_qcm.xlsx) et
[JSON](../static/modeles/modele_import_qcm.json).

Formats reconnus :

- PDF et Word : des questions numérotées (`1.`, `2.`, …), une proposition par ligne (`A)`, `B)`, …), avec
  éventuellement `Réponse : B`. Dans Word, taper les numéros et les lettres à la main : les listes automatiques ne
  sont pas lues.
- Excel : colonnes **Question**, **A** à **D** (jusqu'à **H**), **Réponse**.
- Un PDF **scanné** (image) n'est pas lu.
- JSON :

```json
{"questions": [
  {"text": "2 + 2 = ?", "type": "SINGLE", "points": 1,
   "options": [{"text": "4", "correct": true}, {"text": "5", "correct": false}]}
]}
```

`type` et `points` sont facultatifs. Fichier en UTF-8, 500 questions au plus, propositions A à H. Si une question du
fichier JSON est invalide, rien n'est importé.

Toujours relire la prévisualisation avant de publier : elle sert à vérifier les bonnes réponses.

### Dupliquer un examen

Sur la page de l'examen, carte **Dupliquer** : choisir la **classe cible** puis **Dupliquer en brouillon**. La copie
reprend les questions et les réglages, avec un nouveau code d'accès, sans tentative, inscription ni fenêtre
d'ouverture.

## Publier et communiquer le code

**Publier l'examen** rend les questions **définitives**. Les étudiants saisissent le **code d'accès de l'examen**,
affiché sur sa page. Il est différent du code de classe et ne fonctionne qu'une fois l'examen publié.

- **Inscrire** un étudiant par son matricule : utile pour un retardataire ou un étudiant hors du public visé.
- **Liste d'étudiants (CSV)** : une colonne `matricule`. Elle fait passer l'examen en mode « liste » ; si l'examen
  visait une classe ou un niveau, **seuls les étudiants du fichier restent inscrits**.

### Fenêtre d'ouverture

Carte **Fenêtre d'ouverture** : **Ouverture** et **Fermeture** ; un champ vide ne fixe pas de limite. Avant
l'ouverture, l'étudiant peut valider son code mais pas commencer. Après la fermeture, plus personne ne peut commencer ;
une tentative commencée avant la fermeture va au bout de sa durée.

## Pendant l'examen

- Le chronomètre est géré par le serveur : il continue si l'étudiant ferme la page.
- Pas de retour en arrière. À la fin du temps d'une question, la sélection enregistrée est conservée et l'examen
  avance.
- Quitter le plein écran, changer d'onglet ou quitter la fenêtre plus de 2 secondes (Alt+Tab) est une violation :
  avertissement à la première, clôture à la seconde.
  Recharger la page compte comme une violation ; la fermer peut aussi en enregistrer une.
- **Clôturer** empêche tout nouveau démarrage ; les copies en cours se terminent dans leur temps.

### Imprévus : coupure, panne, alerte

- **Coupure chez un étudiant** (courant, réseau, ordinateur éteint, panne du serveur) : la page d'examen donne
  signe de vie toutes les 10 secondes. Après 30 secondes sans nouvelles, le temps de la copie s'arrête ; il est
  rendu au retour de l'étudiant, jusqu'à **15 minutes au total par copie** (réglage `EXAM_PAUSE_LIMIT_MINUTES`).
  Les réponses enregistrées sont conservées. Sur la page **Résultats**, une copie sans nouvelles porte le badge
  **Déconnecté**. Chaque interruption est notée dans le journal de la copie, avec le temps rendu.
- **Imprévu dans la salle** (alerte incendie, coupure générale, panne constatée) : **Suspendre** (page de
  l'examen ou des résultats) arrête le temps de **toutes** les copies en cours et empêche les nouveaux démarrages.
  Les étudiants voient « Examen suspendu » ; leurs sorties du plein écran ne comptent pas pendant ce temps, mais
  elles sont notées « Ignoré » dans le journal. **Reprendre l'examen** rend à chaque copie la durée de la
  suspension, qui ne compte pas dans les 15 minutes. Pendant une suspension, aucune copie ne peut être rouverte
  ni recevoir du temps : reprendre l'examen d'abord.
- **Au-delà de la limite** : sur la copie, **Accorder du temps** (de 1 à 240 minutes, motif obligatoire). Pour une
  copie en cours, le temps s'ajoute à la question affichée et à l'examen ; les questions suivantes gardent leur
  temps normal. Pour une copie close parce que le temps était écoulé, l'étudiant repart à la question où il s'est
  arrêté, avec ses réponses : cette question repart avec son temps normal, et le temps accordé fixe ce qui reste
  pour l'examen. Une copie clôturée pour sécurité passe par **Autoriser une reprise** (ci-dessous).

Le temps rendu est un **indice** de plus dans le journal : une coupure provoquée exprès (câble débranché,
navigateur tué) ressemble à une vraie. La limite par copie borne l'avantage possible. Les changements d'onglet et
sorties du plein écran faits sans réseau sont envoyés au retour : question encore affichée, ils comptent comme
d'habitude ; question masquée par la pause, ils sont notés « pendant une coupure réseau » sans compter. En cas de
doute, comparer avec ce que le surveillant a vu dans la salle, et baisser `EXAM_PAUSE_LIMIT_MINUTES` si besoin.

### Autoriser une reprise

Sur la copie d'un étudiant clôturée pour sécurité : **Autoriser une reprise** et indiquer le motif. L'étudiant
revient à la même question, ses réponses sont conservées, le temps qui restait lui est rendu et le compteur de
violations repart à zéro. Impossible si le temps était déjà écoulé ou si l'examen est archivé.

## Les résultats

La page des résultats donne les statistiques, la liste des copies (**Copie** pour le détail) et l'**analyse par
question** : taux de réussite, non-réponses, propositions choisies ; les questions réussies à plus de 90 % ou à moins
de 20 % sont signalées.

- **Publier les notes** : tant que ce n'est pas fait (et sauf si l'option a été cochée à la création), les étudiants
  voient seulement « Copie remise ». L'examen doit être publié et aucune copie en cours. **La publication ne peut pas
  être annulée.** Dans la fenêtre de confirmation, la case **Montrer aussi le corrigé** décide si les étudiants voient
  les bonnes réponses sur leur copie corrigée ; sinon ils voient seulement leurs réponses et juste / faux par
  question (à préférer si vous comptez réutiliser le sujet). Ce choix se modifie ensuite sur la page Résultats.
  Le détail des copies n'apparaît aux étudiants **qu'une fois l'examen fermé** (clôture ou date de fermeture
  passée) **et toutes les copies remises** (une tentative commencée avant la fermeture va au bout de sa durée) :
  avant, ils voient seulement leur note, pour qu'aucun corrigé ne circule pendant que d'autres composent. Une fois
  les copies visibles, la reprise après violation n'est plus possible. Une fois les notes publiées, un examen
  fermé ne peut plus être rouvert en repoussant sa date de fermeture.
- **E-mail aux étudiants** : à la publication, chaque étudiant ayant remis sa copie reçoit un e-mail avec un lien vers
  sa copie corrigée (la note n'est pas écrite dans l'e-mail). Un message résume l'envoi (« 24 e-mails envoyés,
  2 échecs, 1 étudiant sans adresse »). Chaque ligne du tableau indique **Prévenu**, **Non prévenu** ou **Sans
  e-mail** ; le bouton **Renvoyer aux étudiants non prévenus** relance les envois ratés (ou une copie remise après
  la publication). Si la note est montrée dès la remise (option de création), aucun e-mail n'est envoyé.
  Pour une très grande classe, l'envoi s'arrête au bout de 18 secondes ; le message indique combien d'étudiants
  restent à prévenir, et **Renvoyer** continue.
- **Exporter** ouvre une fenêtre où cocher les colonnes du fichier, puis **Exporter en Excel** ou **Exporter en
  CSV**. Le modèle **Notes seulement** (matricule, nom, prénom, note sur 20) est coché par défaut ; **Tout le
  détail** donne toutes les colonnes (statut, horaires, score, réponses justes et fausses, violations…). Les
  colonnes gardent toujours le même ordre, et le dernier choix est retenu par le navigateur pour les examens
  suivants. **Imprimer / PDF** donne la liste complète.
- La copie d'un étudiant montre le **journal de sécurité** : *Violation*, *Ignoré* (doublon à moins de 3 secondes),
  *Information* (perte de focus, redimensionnement), *Reprise autorisée*.

Le journal est un **indice**, pas une preuve : un navigateur ordinaire ne verrouille pas le poste, et un événement
peut avoir une cause innocente (notification, appel, panne). Entendre l'étudiant avant toute décision.

Les fichiers exportés contiennent des données personnelles : les garder sur un support protégé.

## Fin de vie d'un examen

Sans tentative, **Supprimer l'examen**. Avec des tentatives, **Archiver l'examen** (une fois les copies en cours
terminées). La suppression définitive est réservée à l'administration.
