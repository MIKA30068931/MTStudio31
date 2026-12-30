# Le réveil du Comte : la vidéo du cercueil, au début de la partie et après chaque sommeil. python3 BP_Reveil.py > BP_Reveil.dsl
# La vidéo n'est pas dans le dépôt : elle se pose dans le projet, Content/Movies/reveil.mp4 (outils/unreal/reveil_creer.py).
from commun import E, nommer_cibles

JEU = '/Game/Glencairn/Jeu/BP_Jeu'
CIEL = '/Game/Glencairn/Jeu/BP_Ciel'
graphes, entrees = [], []
def ev(nom, corps, params=''):
    graphes.append(f'(event `{nom}`' + (f' (params {params})' if params else '') + '\n' + corps + ')')
def mettre(var, val):
    return f'(set `self.{var}` {val})'
def lire(v):
    return f'(`{JEU}.{v}` $Maitre)'
def poser(v, val):
    return f'(set `{JEU}.{v}` $Maitre {val})'
MOUV = '(`Character.CharacterMovement` $Joueur)'
DORT = f'(`{CIEL}.Dort` $Ciel)'

# à la toute première image, le Comte est placé devant son cercueil, comme à la fin de la vidéo
ev('Lancer', f'''(if (not {lire("Presentation")})
  {mettre("Joue", "true")}
  {mettre("T", "0.0")}
  {poser("Film", "true")}
  {poser("Presentation", "true")}
  {poser("Voile", "0.0")}
  (`Actor.DisableInput` :`PlayerController` $PC :`self` $Joueur)
  (`MovementComponent.StopMovementImmediately` :`self` {MOUV})
  (`CharacterMovementComponent.DisableMovement` :`self` {MOUV})
  (%goto $Joueur (0 1500 100) false true)
  (`MediaPlayer.OpenSource` :`self` $Lecteur :`MediaSource` $Source))''')

ev('Finir', f'''(if $Joue
  {mettre("Joue", "false")}
  (`MediaPlayer.Close` :`self` $Lecteur)
  {poser("Film", "false")}
  {poser("Presentation", "false")}
  (`CharacterMovementComponent.SetMovementMode` {MOUV} "MOVE_Walking")
  (`Controller.SetControlRotation` (%rot :`Pitch` -5.0 :`Yaw` -90.0) :`self` $PC)
  (`Actor.EnableInput` :`PlayerController` $PC :`self` $Joueur)
  (`PlayerCameraManager.StartCameraFade` 1.0 0.0 1.5 (struct :`A` 1.0) false false :`self` (`GameplayStatics.GetPlayerCameraManager` 0))
  (`{JEU}.Dire` $Maitre "La nuit tombe. Le Comte s’éveille." 5.0))''')

# la fin de la vidéo ; si le fichier manque, on rend la main au bout de deux secondes et demie
ev('Suivre', f'''{mettre("T", "(+ $T dt)")}
(if (or (and (> $T 2.5) (not (`MediaPlayer.IsPlaying` :`self` $Lecteur))) (> $T 15.0))
  (`self.Finir`))''', '(dt :type Float)')

ev('Guetter', f'''(if {DORT}
  {mettre("Dormait", "true")})
(if (> $Debut 0.0)
  {mettre("Debut", "(- $Debut dt)")}
  (if (<= $Debut 0.0)
    (`self.Lancer`))
  (elif (and $Dormait (not {DORT}))
    {mettre("Dormait", "false")}
    (`self.Lancer`)))''', '(dt :type Float)')

ev('Passer', '''(if (and $Joue (> $T 0.6))
  (`self.Finir`))''')

entrees.append(E(f'''(event `self.ReceiveBeginPlay`
  {mettre("Joueur", "(cast `Character` (`GameplayStatics.GetPlayerCharacter` 0))")}
  {mettre("PC", "(`GameplayStatics.GetPlayerController` 0)")}
  {mettre("Maitre", f'(cast `{JEU}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{JEU}.BP_Jeu_C"))')}
  {mettre("Ciel", f'(cast `{CIEL}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{CIEL}.BP_Ciel_C"))')}
  {mettre("Joue", "false")}
  {mettre("Dormait", "false")}
  {mettre("Debut", "0.2")})'''))
entrees.append(E('''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Joueur) (`KismetSystemLibrary.IsValid` $Maitre) (`KismetSystemLibrary.IsValid` $Ciel))
    (if $Joue
      (`self.Suivre` DeltaSeconds)
      (else
        (`self.Guetter` DeltaSeconds)))))'''))
for touche in ('Enter', 'SpaceBar', 'LeftMouseButton'):
    entrees.append(f'(event `Key|{touche}` :consume false (:`Pressed` (`self.Passer`)))')

print(nommer_cibles('\n\n'.join([E(g) for g in graphes] + entrees)))
