(event `Commencer`
(set `self.Joue` true)
(set `self.Proche` true)
(set `self.T` 0.0)
(set `self.Plan` 0)
(set `self.AvantPos` (`Actor.K2_GetActorLocation` :`self` (`self.Joueur`)))
(set `self.AvantRot` (`Actor.K2_GetActorRotation` :`self` (`self.Joueur`)))
(set `self.AvantCtrl` (`Controller.GetControlRotation` :`self` (`self.PC`)))
(set `self.AvantSang` (`/Game/Glencairn/Jeu/BP_Jeu.Sang` (`self.Maitre`)))
(set `/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`) true)
(set `/Game/Glencairn/Jeu/BP_Jeu.Voile` (`self.Maitre`) 0.0)
(set `/Game/Glencairn/Jeu/BP_Jeu.CarteNom` (`self.Maitre`) "Le grand orgue")
(set `/Game/Glencairn/Jeu/BP_Jeu.CarteSous` (`self.Maitre`) "Toccata en ré mineur — J.-S. Bach")
(set `/Game/Glencairn/Jeu/BP_Jeu.CarteTexte` (`self.Maitre`) "Le Comte joue pour lui seul.")
(set `/Game/Glencairn/Jeu/BP_Jeu.CarteAide` (`self.Maitre`) "E ou clic : se lever")
(`Actor.DisableInput` :`PlayerController` (`self.PC`) :`self` (`self.Joueur`))
(`MovementComponent.StopMovementImmediately` :`self` (`Character.CharacterMovement` (`self.Joueur`)))
(`CharacterMovementComponent.DisableMovement` :`self` (`Character.CharacterMovement` (`self.Joueur`)))
(`Actor.SetActorEnableCollision` false :`self` (`self.Joueur`))
(`Actor.K2_SetActorLocation` (`self.Siege`) false true :`self` (`self.Joueur`))
(`Actor.K2_SetActorRotation` (`KismetMathLibrary.MakeRotator` :`Yaw` 0.0) true :`self` (`self.Joueur`))
(`SkeletalMeshComponent.PlayAnimation` (`self.Geste`) false :`self` (`Character.Mesh` (`self.Joueur`)))
(set `self.Son` (`GameplayStatics.SpawnSound2D` :`Sound` (`self.Morceau`)))
(`self.Cadrer`)
(`PlayerController.SetViewTargetWithBlend` :`self` (`self.PC`) :`NewViewTarget` (`self.Camera`)))

(event `Cadrer`
(for n (range 4)
  (if (>= (`self.T`) (`|GetArrayItem` (`self.Instants`) n))
    (set `self.Plan` n)))
(bind debut (`|GetArrayItem` (`self.Instants`) (`self.Plan`)))
(bind fin (select `bool` (< (`self.Plan`) 3) :`false` (`self.Duree`) :`true` (`|GetArrayItem` (`self.Instants`) (`KismetMathLibrary.FMin` 3 (+ (`self.Plan`) 1)))))
(bind k (`KismetMathLibrary.FClamp` (/ (- (`self.T`) debut) (- fin debut)) 0.0 1.0))
(bind cam (`KismetMathLibrary.VLerp` (`|GetArrayItem` (`self.Places`) (`self.Plan`)) (`|GetArrayItem` (`self.PlacesFin`) (`self.Plan`)) k))
(`Actor.K2_SetActorLocationAndRotation` cam (`KismetMathLibrary.FindLookAtRotation` cam (`|GetArrayItem` (`self.Vises`) (`self.Plan`))) false true :`self` (`self.Camera`)))

(event `Finir`
(if (`self.Joue`)
  (set `self.Joue` false)
  (if (`KismetSystemLibrary.IsValid` (`self.Son`))
    (`AudioComponent.FadeOut` 0.8 0.0 :`self` (`self.Son`)))
  (`SkeletalMeshComponent.SetAnimationMode` "AnimationBlueprint" :`self` (`Character.Mesh` (`self.Joueur`)))
  (`Actor.SetActorEnableCollision` true :`self` (`self.Joueur`))
  (`Actor.K2_SetActorLocation` (`self.AvantPos`) false true :`self` (`self.Joueur`))
  (`Actor.K2_SetActorRotation` (`self.AvantRot`) true :`self` (`self.Joueur`))
  (`CharacterMovementComponent.SetMovementMode` "MOVE_Walking" :`self` (`Character.CharacterMovement` (`self.Joueur`)))
  (`Controller.SetControlRotation` (`self.AvantCtrl`) :`self` (`self.PC`))
  (`Actor.EnableInput` :`PlayerController` (`self.PC`) :`self` (`self.Joueur`))
  (`PlayerController.SetViewTargetWithBlend` :`self` (`self.PC`) :`NewViewTarget` (`self.Joueur`))
  (set `/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`) false)
  (set `/Game/Glencairn/Jeu/BP_Jeu.Sang` (`self.Maitre`) (`self.AvantSang`))))

(event `Suivre` (params (dt :type Float))
(set `self.T` (+ (`self.T`) dt))
(`self.Cadrer`)
(if (> (`self.T`) 7.0)
  (set `/Game/Glencairn/Jeu/BP_Jeu.CarteNom` (`self.Maitre`) "")
  (set `/Game/Glencairn/Jeu/BP_Jeu.CarteSous` (`self.Maitre`) "")
  (set `/Game/Glencairn/Jeu/BP_Jeu.CarteTexte` (`self.Maitre`) ""))
(if (> (`self.T`) (`self.Duree`))
  (`self.Finir`)))

(event `Guetter`
(bind p (`Actor.K2_GetActorLocation` :`self` (`self.Joueur`)))
(bind pres (and (< (`KismetMathLibrary.Vector_Distance2D` p (`self.Siege`)) 280.0) (< (`KismetMathLibrary.Abs` (- (.z p) (.z (`self.Siege`)))) 100.0) (and (not (`/Game/Glencairn/Jeu/BP_Jeu.EnDefi` (`self.Maitre`))) (not (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`))) (not (`/Game/Glencairn/Jeu/BP_Jeu.Chauve` (`self.Maitre`))) (not (`/Game/Glencairn/Jeu/BP_Ciel.Dort` (`self.Ciel`))))))
(if (and pres (not (`self.Proche`)))
  (`/Game/Glencairn/Jeu/BP_Jeu.Dire` "E : jouer de l’orgue" 3.0 :`self` (`self.Maitre`)))
(set `self.Proche` pres))

(event `Appui`
(if (`self.Joue`)
  (if (> (`self.T`) 0.6)
    (`self.Finir`))
  (else
    (if (and (`self.Proche`) (and (not (`/Game/Glencairn/Jeu/BP_Jeu.EnDefi` (`self.Maitre`))) (not (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`))) (not (`/Game/Glencairn/Jeu/BP_Jeu.Chauve` (`self.Maitre`))) (not (`/Game/Glencairn/Jeu/BP_Ciel.Dort` (`self.Ciel`)))))
      (`self.Commencer`)))))

(event `Quitter`
(if (and (`self.Joue`) (> (`self.T`) 0.6))
  (`self.Finir`)))

(event `self.ReceiveBeginPlay`
  (set `self.Joueur` (cast `Character` (`GameplayStatics.GetPlayerCharacter` 0)))
  (set `self.PC` (`GameplayStatics.GetPlayerController` 0))
  (set `self.Maitre` (cast `/Game/Glencairn/Jeu/BP_Jeu` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Jeu.BP_Jeu_C")))
  (set `self.Ciel` (cast `/Game/Glencairn/Jeu/BP_Ciel` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Ciel.BP_Ciel_C")))
  (set `self.Joue` false)
  (set `self.Proche` false))

(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` (`self.Joueur`)) (`KismetSystemLibrary.IsValid` (`self.Maitre`)) (`KismetSystemLibrary.IsValid` (`self.Ciel`)))
    (if (`self.Joue`)
      (`self.Suivre` DeltaSeconds)
      (else
        (`self.Guetter`)))))

(event `Key|E` :consume false (:`Pressed` (`self.Appui`)))

(event `Key|LeftMouseButton` :consume false (:`Pressed` (`self.Quitter`)))

(event `Key|Enter` :consume false (:`Pressed` (`self.Quitter`)))
