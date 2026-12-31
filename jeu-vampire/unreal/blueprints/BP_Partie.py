# La partie : sauvegarde automatique (comme src/sauvegarde.js) et état de la carte affichée par BP_HUD.
# python3 BP_Partie.py > BP_Partie.dsl
from commun import E, cat, nommer_cibles

D = '/Game/Glencairn/Jeu'
JEU, CIEL, PRES, REVEIL, DEFIS, SAUVE = (f'{D}/BP_{n}' for n in ('Jeu', 'Ciel', 'Presentations', 'Reveil', 'Defis', 'Sauvegarde'))
PARTIE, MARQUES = '"Glencairn_Partie"', '"Glencairn_Marques"'
graphes, entrees = [], []
def ev(nom, corps, params=''):
    graphes.append(f'(event `{nom}`' + (f' (params {params})' if params else '') + '\n' + corps + ')')
def mettre(var, val):
    return f'(set `self.{var}` {val})'
def autre(classe, v, obj):
    return f'(`{classe}.{v}` {obj})'
def lire(v):
    return autre(JEU, v, '$Jeu')
def poser(classe, v, obj, val):
    return f'(set `{classe}.{v}` {obj} {val})'
def dire(texte, duree=4.0):
    return f'(`{JEU}.Dire` $Jeu {texte} {duree})'
def existe(fente):
    return f'(`GameplayStatics.DoesSaveGameExist` :`SlotName` {fente} :`UserIndex` 0)'
def charger(nom, fente):
    return f'(bind {nom} (cast `{SAUVE}` (`GameplayStatics.LoadGameFromSlot` :`SlotName` {fente} :`UserIndex` 0)))'
def creer(nom):
    return f'(bind {nom} (cast `{SAUVE}` (`GameplayStatics.CreateSaveGameObject` :`SaveGameClass` "{SAUVE}.BP_Sauvegarde_C")))'
def ecrire(obj, fente):
    return f'(`GameplayStatics.SaveGameToSlot` :`SaveGameObject` {obj} :`SlotName` {fente} :`UserIndex` 0)'
MOUV = '(`Character.CharacterMovement` $Joueur)'
def acteur(classe):
    return f'(cast `{classe}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{classe}.{classe.split("/")[-1]}_C"))'

# les marques du Livre des Défis, gardées à part : une nouvelle partie ne les efface pas
ev('SauverMarques', f'''(if (== (%len {autre(DEFIS, "Faits", "$Defis")}) 16)
  {creer("m")}
  {poser(SAUVE, "Faits", "m", autre(DEFIS, "Faits", "$Defis"))}
  {ecrire("m", MARQUES)})''')

# la position n'est retenue que sur la terre ferme, hors cinéma, hors vol
ev('Retenir', f'''(if (and (and (not {lire("Presentation")}) (not {lire("Chauve")})) (and (not (`{CIEL}.Dort` $Ciel)) (and (`KismetSystemLibrary.IsValid` $PC) (`NavMovementComponent.IsMovingOnGround` :`self` {MOUV}))))
  {mettre("Pos", "(%pos $Joueur)")}
  {mettre("Lacet", "(.yaw (`Controller.GetControlRotation` :`self` $PC))")}
  {mettre("PosOk", "true")})''')

ev('Sauver', f'''(if (and (and $Pret (not $Effacee)) (and (`KismetSystemLibrary.IsValid` $Jeu) (`KismetSystemLibrary.IsValid` $Joueur)))
  (`self.SauverMarques`)
  (if {lire("Fini")}
    (if {existe(PARTIE)}
      (`GameplayStatics.DeleteGameInSlot` :`SlotName` {PARTIE} :`UserIndex` 0))
    (else
      (if (and (not {lire("EnDefi")}) (not {lire("Presentation")}))
        (`self.Retenir`)
        {creer("s")}
        {poser(SAUVE, "Sceaux", "s", lire("Sceaux"))}
        {poser(SAUVE, "NbSceaux", "s", lire("NbSceaux"))}
        {poser(SAUVE, "Sang", "s", lire("Sang"))}
        {poser(SAUVE, "Jour", "s", f"(`{CIEL}.Jour` $Ciel)")}
        {poser(SAUVE, "Saison", "s", f"(`{CIEL}.Saison` $Ciel)")}
        {poser(SAUVE, "Vues", "s", autre(PRES, "Vu", "$Pres"))}
        {poser(SAUVE, "Pos", "s", "$Pos")}
        {poser(SAUVE, "Lacet", "s", "$Lacet")}
        {poser(SAUVE, "PosOk", "s", "$PosOk")}
        {ecrire("s", PARTIE)}))))''')

# la partie retrouvée : sceaux, sang, saison, pièces déjà présentées et dernier endroit sûr
ev('Charger', f'''{mettre("Pret", "true")}
(if {existe(MARQUES)}
  {charger("m", MARQUES)}
  (if (== (%len (`{SAUVE}.Faits` m)) 16)
    {poser(DEFIS, "Faits", "$Defis", f"(`{SAUVE}.Faits` m)")}))
(if {existe(PARTIE)}
  {charger("s", PARTIE)}
  (if (== (%len (`{SAUVE}.Sceaux` s)) 5)
    {poser(JEU, "Sceaux", "$Jeu", f"(`{SAUVE}.Sceaux` s)")}
    {poser(JEU, "NbSceaux", "$Jeu", f"(`{SAUVE}.NbSceaux` s)")})
  {poser(JEU, "Sang", "$Jeu", f"(%max 40.0 (`{SAUVE}.Sang` s))")}
  {poser(CIEL, "Jour", "$Ciel", f"(`{SAUVE}.Jour` s)")}
  {poser(CIEL, "Saison", "$Ciel", f"(`{SAUVE}.Saison` s)")}
  (`{CIEL}.TirerMeteo` :`self` $Ciel)
  (if (== (%len (`{SAUVE}.Vues` s)) 17)
    {poser(PRES, "Vu", "$Pres", f"(`{SAUVE}.Vues` s)")})
  (`self.Gardes`)
  {mettre("Pos", f"(`{SAUVE}.Pos` s)")}
  {mettre("Lacet", f"(`{SAUVE}.Lacet` s)")}
  {mettre("PosOk", f"(`{SAUVE}.PosOk` s)")}
  (if (and $PosOk (or (> (%d2 $Pos (%vec 0.0 1800.0 0.0)) 450.0) (> (.z $Pos) 300.0)))
    {poser(REVEIL, "Debut", "$Reveil", "-1.0")}
    (%goto $Joueur (+ $Pos (%vec 0.0 0.0 4.0)) false true)
    (`Controller.SetControlRotation` (%rot :`Pitch` -10.0 :`Yaw` $Lacet) :`self` $PC))
  {dire(cat('"Bon retour, Comte. Sceaux retrouvés : "', f'(%str {lire("NbSceaux")})', '"/5.   (N deux fois : nouvelle partie)"'), 8.0)})''')

# la garnison déjà saignée reste à terre
ev('Gardes', f'''(if (`|GetArrayItem` {lire("Sceaux")} 2)
  (for g (range 3)
    (`{JEU}.Jouer` g {lire("AnimMort")} false :`self` $Jeu)
    (%set {lire("GMort")} g true)
    (%cacher (`|GetArrayItem` {lire("Cones")} g) true)))''')

ev('Nouvelle', f'''(if (> $TNouvelle 0.0)
  (`self.SauverMarques`)
  {mettre("Effacee", "true")}
  (if {existe(PARTIE)}
    (`GameplayStatics.DeleteGameInSlot` :`SlotName` {PARTIE} :`UserIndex` 0))
  (`GameplayStatics.OpenLevel` :`LevelName` (`GameplayStatics.GetCurrentLevelName` true))
  (else
    {mettre("TNouvelle", "4.0")}
    {dire('"Appuyez encore sur N pour effacer la partie et recommencer (les défis réussis sont gardés)."', 4.0)}))''')

ev('Basculer', '(set `self.MapMode` (`KismetMathLibrary.Percent_IntInt` (+ (`self.MapMode`) 1) 3))')

entrees.append(E(f'''(event `self.ReceiveBeginPlay`
  {mettre("Joueur", "(cast `Character` (`GameplayStatics.GetPlayerCharacter` 0))")}
  {mettre("PC", "(`GameplayStatics.GetPlayerController` 0)")}
  {mettre("Jeu", acteur(JEU))}
  {mettre("Ciel", acteur(CIEL))}
  {mettre("Pres", acteur(PRES))}
  {mettre("Reveil", acteur(REVEIL))}
  {mettre("Defis", acteur(DEFIS))}
  {mettre("Pret", "false")}
  {mettre("Effacee", "false")}
  {mettre("TSauve", "5.0")})'''))
entrees.append(E('''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Joueur) (`KismetSystemLibrary.IsValid` $Jeu) (`KismetSystemLibrary.IsValid` $Ciel))
    (if $Pret
      (set `self.TNouvelle` (- $TNouvelle DeltaSeconds))
      (set `self.TSauve` (- $TSauve DeltaSeconds))
      (if (<= $TSauve 0.0)
        (set `self.TSauve` 5.0)
        (`self.Sauver`))
      (else
        (`self.Charger`)))))'''))
entrees.append('(event `self.ReceiveEndPlay` (params (EndPlayReason))\n  ' + E('(`self.Sauver`)') + ')')
entrees.append('(event `Key|Tab` :consume false (:`Pressed` (`self.Basculer`)))')
entrees.append(E(f'''(event `Key|P` :consume false (:`Pressed` (if (and (not {lire("EnDefi")}) (not {lire("Presentation")}))
  (`self.Sauver`)
  {dire('"Partie sauvegardée."', 2.0)})))'''))
entrees.append('(event `Key|N` :consume false (:`Pressed` (`self.Nouvelle`)))')

print(nommer_cibles('\n\n'.join([E(g) for g in graphes] + entrees)))
