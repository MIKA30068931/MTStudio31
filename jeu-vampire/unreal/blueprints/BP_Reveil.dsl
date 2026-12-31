(event `LancerCoucher`
(if (not (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`)))
  (set `self.Joue` true)
  (set `self.Soir` true)
  (set `self.T` 0.0)
  (set `/Game/Glencairn/Jeu/BP_Jeu.Film` (`self.Maitre`) true)
  (set `/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`) true)
  (set `/Game/Glencairn/Jeu/BP_Jeu.Voile` (`self.Maitre`) 0.0)
  (`MediaPlayer.OpenSource` :`self` (`self.Lecteur`) :`MediaSource` (`self.SourceCoucher`))))

(event `LancerReveil`
(if (not (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`)))
  (set `self.Joue` true)
  (set `self.Soir` false)
  (set `self.T` 0.0)
  (set `/Game/Glencairn/Jeu/BP_Jeu.Film` (`self.Maitre`) true)
  (set `/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`) true)
  (set `/Game/Glencairn/Jeu/BP_Jeu.Voile` (`self.Maitre`) 0.0)
  (`Actor.DisableInput` :`PlayerController` (`self.PC`) :`self` (`self.Joueur`))
  (`MovementComponent.StopMovementImmediately` :`self` (`Character.CharacterMovement` (`self.Joueur`)))
  (`CharacterMovementComponent.DisableMovement` :`self` (`Character.CharacterMovement` (`self.Joueur`)))
  (`Actor.K2_SetActorLocation` (0 1500 100) false true :`self` (`self.Joueur`))
  (`MediaPlayer.OpenSource` :`self` (`self.Lecteur`) :`MediaSource` (`self.Source`))))

(event `Finir`
(if (`self.Joue`)
  (set `self.Joue` false)
  (`MediaPlayer.Close` :`self` (`self.Lecteur`))
  (set `/Game/Glencairn/Jeu/BP_Jeu.Film` (`self.Maitre`) false)
  (set `/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`) false)
  (if (`self.Soir`)
    (`/Game/Glencairn/Jeu/BP_Jeu.Dire` "Le Comte dormira jusqu’à la nuit…" 4.5 :`self` (`self.Maitre`))
    (else
      (`CharacterMovementComponent.SetMovementMode` "MOVE_Walking" :`self` (`Character.CharacterMovement` (`self.Joueur`)))
      (`Controller.SetControlRotation` (`KismetMathLibrary.MakeRotator` :`Pitch` -5.0 :`Yaw` -90.0) :`self` (`self.PC`))
      (`Actor.EnableInput` :`PlayerController` (`self.PC`) :`self` (`self.Joueur`))
      (`PlayerCameraManager.StartCameraFade` 1.0 0.0 1.5 (struct :`A` 1.0) false false :`self` (`GameplayStatics.GetPlayerCameraManager` 0))
      (`/Game/Glencairn/Jeu/BP_Jeu.Dire` "La nuit tombe. Le Comte s’éveille." 5.0 :`self` (`self.Maitre`))))))

(event `Suivre` (params (dt :type Float))
(set `self.T` (+ (`self.T`) dt))
(if (or (and (> (`self.T`) 2.5) (not (`MediaPlayer.IsPlaying` :`self` (`self.Lecteur`)))) (> (`self.T`) 15.0))
  (`self.Finir`)))

(event `Guetter` (params (dt :type Float))
(if (and (`/Game/Glencairn/Jeu/BP_Ciel.Dort` (`self.Ciel`)) (and (not (`self.Dormait`)) (not (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`)))))
  (set `self.Dormait` true)
  (`self.LancerCoucher`))
(if (> (`self.Debut`) 0.0)
  (set `self.Debut` (- (`self.Debut`) (`KismetMathLibrary.FMin` dt 0.05)))
  (if (<= (`self.Debut`) 0.0)
    (`self.LancerReveil`))
  (elif (and (`self.Dormait`) (and (not (`/Game/Glencairn/Jeu/BP_Ciel.Dort` (`self.Ciel`))) (not (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`)))))
    (set `self.Dormait` false)
    (`self.LancerReveil`))))

(event `Passer`
(if (and (`self.Joue`) (> (`self.T`) 0.6))
  (`self.Finir`)))

(event `self.ReceiveBeginPlay`
  (set `self.Joueur` (cast `Character` (`GameplayStatics.GetPlayerCharacter` 0)))
  (set `self.PC` (`GameplayStatics.GetPlayerController` 0))
  (set `self.Maitre` (cast `/Game/Glencairn/Jeu/BP_Jeu` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Jeu.BP_Jeu_C")))
  (set `self.Ciel` (cast `/Game/Glencairn/Jeu/BP_Ciel` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Ciel.BP_Ciel_C")))
  (set `self.Joue` false)
  (set `self.Dormait` false)
  (set `self.Debut` 0.2))

(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` (`self.Joueur`)) (`KismetSystemLibrary.IsValid` (`self.Maitre`)) (`KismetSystemLibrary.IsValid` (`self.Ciel`)))
    (if (`self.Joue`)
      (`self.Suivre` DeltaSeconds)
      (else
        (`self.Guetter` DeltaSeconds)))))

(event `Key|Enter` :consume false (:`Pressed` (`self.Passer`)))

(event `Key|SpaceBar` :consume false (:`Pressed` (`self.Passer`)))

(event `Key|LeftMouseButton` :consume false (:`Pressed` (`self.Passer`)))
