# Les vidéos du Comte : réveil au début de la partie, coucher et réveil à chaque sommeil, envol avant chaque transformation. python3 BP_Reveil.py > BP_Reveil.dsl
# Les vidéos ne sont pas dans le dépôt : elles se posent dans le projet, Content/Movies/reveil.mp4, coucher.mp4 et chauve.mp4 (outils/unreal/reveil_creer.py).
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

def cinema(soir, envol=False):
    return f'''{mettre("Joue", "true")}
  {mettre("Soir", "true" if soir else "false")}
  {mettre("Envol", "true" if envol else "false")}
  {mettre("T", "0.0")}
  {poser("Film", "true")}
  {poser("Presentation", "true")}
  {poser("Voile", "0.0")}'''

# le coucher : BP_Ciel a déjà allongé le Comte ; son sommeil attend la fin de la vidéo (il ne compte pas pendant une cinématique)
ev('LancerCoucher', f'''(if (not {lire("Presentation")})
  {cinema(True)}
  (`MediaPlayer.OpenSource` :`self` $Lecteur :`MediaSource` $SourceCoucher))''')

# le réveil : le Comte est placé devant son cercueil, comme à la fin de la vidéo
ev('LancerReveil', f'''(if (not {lire("Presentation")})
  {cinema(False)}
  (`Actor.DisableInput` :`PlayerController` $PC :`self` $Joueur)
  (`MovementComponent.StopMovementImmediately` :`self` {MOUV})
  (`CharacterMovementComponent.DisableMovement` :`self` {MOUV})
  (%goto $Joueur (0 1500 100) false true)
  (`MediaPlayer.OpenSource` :`self` $Lecteur :`MediaSource` $Source))''')

# avant chaque transformation : la vidéo des volutes et de l'envol, puis la chauve-souris
ev('LancerEnvol', f'''(if (not {lire("Presentation")})
  {cinema(False, True)}
  (`Actor.DisableInput` :`PlayerController` $PC :`self` $Joueur)
  (`MovementComponent.StopMovementImmediately` :`self` {MOUV})
  (`CharacterMovementComponent.DisableMovement` :`self` {MOUV})
  (`MediaPlayer.OpenSource` :`self` $Lecteur :`MediaSource` $SourceEnvol))''')

ev('Finir', f'''(if $Joue
  {mettre("Joue", "false")}
  (`MediaPlayer.Close` :`self` $Lecteur)
  {poser("Film", "false")}
  {poser("Presentation", "false")}
  (if $Soir
    (`{JEU}.Dire` $Maitre "Le Comte dormira jusqu’à la nuit…" 4.5)
    (elif $Envol
      (`CharacterMovementComponent.SetMovementMode` {MOUV} "MOVE_Walking")
      (`Actor.EnableInput` :`PlayerController` $PC :`self` $Joueur)
      (`{JEU}.Transformer` $Maitre)
    (else
      (`CharacterMovementComponent.SetMovementMode` {MOUV} "MOVE_Walking")
      (`Controller.SetControlRotation` (%rot :`Pitch` -5.0 :`Yaw` -90.0) :`self` $PC)
      (`Actor.EnableInput` :`PlayerController` $PC :`self` $Joueur)
      (`PlayerCameraManager.StartCameraFade` 1.0 0.0 1.5 (struct :`A` 1.0) false false :`self` (`GameplayStatics.GetPlayerCameraManager` 0))
      (`{JEU}.Dire` $Maitre "La nuit tombe. Le Comte s’éveille." 5.0)))))''')

# la fin de la vidéo ; si le fichier manque, on rend la main au bout de deux secondes et demie
ev('Suivre', f'''{mettre("T", "(+ $T dt)")}
(if (or (and (> $T 2.5) (not (`MediaPlayer.IsPlaying` :`self` $Lecteur))) (> $T 15.0))
  (`self.Finir`))''', '(dt :type Float)')

ev('Guetter', f'''(if {lire("DemandeChauve")}
  {poser("DemandeChauve", "false")}
  (`self.LancerEnvol`))
(if (and {DORT} (not $Dormait))
  {mettre("Dormait", "true")}
  (`self.LancerCoucher`))
(if (> $Debut 0.0)
  {mettre("Debut", "(- $Debut dt)")}
  (if (<= $Debut 0.0)
    (`self.LancerReveil`))
  (elif (and $Dormait (not {DORT}))
    {mettre("Dormait", "false")}
    (`self.LancerReveil`)))''', '(dt :type Float)')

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
