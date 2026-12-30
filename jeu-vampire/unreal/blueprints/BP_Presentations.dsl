(event `Guetter`
(bind p (`Actor.K2_GetActorLocation` :`self` (`self.Joueur`)))
(bind pied (- (.z p) 95.0))
(for i (range 17)
  (bind a (`|GetArrayItem` (`self.RectMin`) i))
  (bind b (`|GetArrayItem` (`self.RectMax`) i))
  (if (and (not (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`))) (not (`|GetArrayItem` (`self.Vu`) i)) (>= (.x p) (.x a)) (<= (.x p) (.x b)) (>= (.y p) (.y a)) (<= (.y p) (.y b)) (>= pied (.z a)) (< pied (.z b)))
    (set `self.Piece` i)
    (`self.Lancer`))))

(event `Lancer`
(`KismetArrayLibrary.Array_Set` (`self.Vu`) (`self.Piece`) true)
(set `self.T` 0.0)
(set `self.AvantPos` (`Actor.K2_GetActorLocation` :`self` (`self.Joueur`)))
(set `self.AvantRot` (`Actor.K2_GetActorRotation` :`self` (`self.Joueur`)))
(set `self.AvantCtrl` (`Controller.GetControlRotation` :`self` (`self.PC`)))
(set `self.AvantSang` (`/Game/Glencairn/Jeu/BP_Jeu.Sang` (`self.Maitre`)))
(set `self.AvantVitesse` (`CharacterMovementComponent.MaxWalkSpeed` (`Character.CharacterMovement` (`self.Joueur`))))
(set `/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`) true)
(set `/Game/Glencairn/Jeu/BP_Jeu.Voile` (`self.Maitre`) 0.0)
(set `/Game/Glencairn/Jeu/BP_Jeu.CarteNom` (`self.Maitre`) (`|GetArrayItem` (`self.Noms`) (`self.Piece`)))
(set `/Game/Glencairn/Jeu/BP_Jeu.CarteSous` (`self.Maitre`) (`|GetArrayItem` (`self.Sous`) (`self.Piece`)))
(set `/Game/Glencairn/Jeu/BP_Jeu.CarteTexte` (`self.Maitre`) (`|GetArrayItem` (`self.Textes`) (`self.Piece`)))
(`Actor.DisableInput` :`PlayerController` (`self.PC`) :`self` (`self.Joueur`))
(`MovementComponent.StopMovementImmediately` :`self` (`Character.CharacterMovement` (`self.Joueur`)))
(set `CharacterMovementComponent.MaxWalkSpeed` (`Character.CharacterMovement` (`self.Joueur`)) 105.0)
(`Actor.K2_SetActorLocation` (+ (`|GetArrayItem` (`self.Departs`) (`self.Piece`)) (`KismetMathLibrary.MakeVector` 0.0 0.0 96.0)) false true :`self` (`self.Joueur`))
(`Actor.K2_SetActorRotation` (`KismetMathLibrary.MakeRotator` :`Yaw` (`|GetArrayItem` (`self.Caps`) (`self.Piece`))) true :`self` (`self.Joueur`))
(`self.Cadrer`)
(`PlayerController.SetViewTargetWithBlend` :`self` (`self.PC`) :`NewViewTarget` (`self.CameraP`)))

(event `Cadrer`
(bind p (`Actor.K2_GetActorLocation` :`self` (`self.Joueur`)))
(bind un (< (`self.T`) 2.73))
(bind t (`KismetMathLibrary.FClamp` (select `bool` un :`false` (/ (- (`self.T`) 2.73) 3.77) :`true` (/ (`self.T`) 2.73)) 0.0 1.0))
(bind k (select `bool` un :`false` (- 1.0 (* (- 1.0 t) (- 1.0 t))) :`true` t))
(bind cam (select `bool` un :`false` (`KismetMathLibrary.VLerp` (`|GetArrayItem` (`self.LargeA`) (`self.Piece`)) (`|GetArrayItem` (`self.LargeB`) (`self.Piece`)) k) :`true` (`KismetMathLibrary.VLerp` (`|GetArrayItem` (`self.FaceA`) (`self.Piece`)) (`|GetArrayItem` (`self.FaceB`) (`self.Piece`)) k)))
(bind dx (- (.x p) (.x cam)))
(bind dy (- (.y p) (.y cam)))
(bind n (`KismetMathLibrary.FMax` 1.0 (`KismetMathLibrary.Vector_Distance2D` p cam)))
(bind devant (`KismetMathLibrary.MakeVector` (+ (.x p) (* 75.0 (/ dy n))) (- (.y p) (* 75.0 (/ dx n))) (+ (.z p) 45.0)))
(bind cible (select `bool` un :`false` (`KismetMathLibrary.VLerp` (`|GetArrayItem` (`self.ViseA`) (`self.Piece`)) (`|GetArrayItem` (`self.ViseB`) (`self.Piece`)) k) :`true` devant))
(`Actor.K2_SetActorLocationAndRotation` cam (`KismetMathLibrary.FindLookAtRotation` cam cible) false true :`self` (`self.CameraP`)))

(event `Jouer` (params (dt :type Float))
(set `self.T` (+ (`self.T`) dt))
(bind p (`Actor.K2_GetActorLocation` :`self` (`self.Joueur`)))
(bind but (`|GetArrayItem` (`self.Arrets`) (`self.Piece`)))
(bind reste (`KismetMathLibrary.Vector_Distance2D` p but))
(if (> reste 8.0)
  (`Pawn.AddMovementInput` :`self` (`self.Joueur`) (`KismetMathLibrary.MakeVector` (/ (- (.x but) (.x p)) reste) (/ (- (.y but) (.y p)) reste) 0.0) 1.0))
(`self.Cadrer`)
(if (> (`self.T`) 6.5)
  (`self.Finir`)))

(event `Finir`
(if (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`))
  (set `/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`) false)
  (`MovementComponent.StopMovementImmediately` :`self` (`Character.CharacterMovement` (`self.Joueur`)))
  (set `CharacterMovementComponent.MaxWalkSpeed` (`Character.CharacterMovement` (`self.Joueur`)) (`self.AvantVitesse`))
  (`Actor.K2_SetActorLocation` (`self.AvantPos`) false true :`self` (`self.Joueur`))
  (`Actor.K2_SetActorRotation` (`self.AvantRot`) true :`self` (`self.Joueur`))
  (`Controller.SetControlRotation` (`self.AvantCtrl`) :`self` (`self.PC`))
  (`Actor.EnableInput` :`PlayerController` (`self.PC`) :`self` (`self.Joueur`))
  (`PlayerController.SetViewTargetWithBlend` :`self` (`self.PC`) :`NewViewTarget` (`self.Joueur`))
  (set `/Game/Glencairn/Jeu/BP_Jeu.Sang` (`self.Maitre`) (`self.AvantSang`))
  (set `/Game/Glencairn/Jeu/BP_Jeu.Piece` (`self.Maitre`) 0)))

(event `Passer`
(if (and (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`)) (> (`self.T`) 0.5))
  (`self.Finir`)))

(event `Basculer`
(if (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`))
  (set `self.Actif` false)
  (`self.Finir`)
  (`/Game/Glencairn/Jeu/BP_Jeu.Dire` "Présentations des pièces coupées (K pour les revoir)" 3.0 :`self` (`self.Maitre`))
  (else
    (set `self.Actif` (not (`self.Actif`)))
    (if (`self.Actif`)
      (for i (range 17)
        (`KismetArrayLibrary.Array_Set` (`self.Vu`) i false))
      (`/Game/Glencairn/Jeu/BP_Jeu.Dire` "Présentations des pièces rétablies" 3.0 :`self` (`self.Maitre`))
      (else
        (`/Game/Glencairn/Jeu/BP_Jeu.Dire` "Présentations des pièces coupées (K pour les revoir)" 3.0 :`self` (`self.Maitre`)))))))

(event `self.ReceiveBeginPlay`
  (set `self.Joueur` (cast `Character` (`GameplayStatics.GetPlayerCharacter` 0)))
  (set `self.PC` (`GameplayStatics.GetPlayerController` 0))
  (set `self.Maitre` (cast `/Game/Glencairn/Jeu/BP_Jeu` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Jeu.BP_Jeu_C")))
  (set `self.Ciel` (cast `/Game/Glencairn/Jeu/BP_Ciel` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Ciel.BP_Ciel_C")))
  (set `self.Actif` true)
  (set `self.Attente` 1.5)
  (`KismetArrayLibrary.Array_Clear` (`self.Vu`))
  (for i (range 17)
    (`KismetArrayLibrary.Array_Add` (`self.Vu`) false)))

(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` (`self.Joueur`)) (`KismetSystemLibrary.IsValid` (`self.Maitre`)) (`KismetSystemLibrary.IsValid` (`self.Ciel`)))
    (if (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Maitre`))
      (`self.Jouer` DeltaSeconds)
      (else
        (set `self.Attente` (- (`self.Attente`) DeltaSeconds))
        (if (and (`self.Actif`) (<= (`self.Attente`) 0.0) (not (`/Game/Glencairn/Jeu/BP_Ciel.Dort` (`self.Ciel`))) (not (`/Game/Glencairn/Jeu/BP_Jeu.Chauve` (`self.Maitre`))) (< (`KismetMathLibrary.Abs` (.z (`Actor.GetVelocity` (`self.Joueur`)))) 50.0))
          (`self.Guetter`))))))

(event `Key|LeftMouseButton` :consume false (:`Pressed` (`self.Passer`)))

(event `Key|Enter` :consume false (:`Pressed` (`self.Passer`)))

(event `Key|SpaceBar` :consume false (:`Pressed` (`self.Passer`)))

(event `Key|K` :consume false (:`Pressed` (`self.Basculer`)))
