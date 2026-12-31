(event `SauverMarques`
(if (== (`KismetArrayLibrary.Array_Length` (`/Game/Glencairn/Jeu/BP_Defis.Faits` (`self.Defis`))) 16)
  (bind m (cast `/Game/Glencairn/Jeu/BP_Sauvegarde` (`GameplayStatics.CreateSaveGameObject` :`SaveGameClass` "/Game/Glencairn/Jeu/BP_Sauvegarde.BP_Sauvegarde_C")))
  (set `/Game/Glencairn/Jeu/BP_Sauvegarde.Faits` m (`/Game/Glencairn/Jeu/BP_Defis.Faits` (`self.Defis`)))
  (`GameplayStatics.SaveGameToSlot` :`SaveGameObject` m :`SlotName` "Glencairn_Marques" :`UserIndex` 0)))

(event `Retenir`
(if (and (and (not (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Jeu`))) (not (`/Game/Glencairn/Jeu/BP_Jeu.Chauve` (`self.Jeu`)))) (and (not (`/Game/Glencairn/Jeu/BP_Ciel.Dort` (`self.Ciel`))) (and (`KismetSystemLibrary.IsValid` (`self.PC`)) (`NavMovementComponent.IsMovingOnGround` :`self` (`Character.CharacterMovement` (`self.Joueur`))))))
  (set `self.Pos` (`Actor.K2_GetActorLocation` :`self` (`self.Joueur`)))
  (set `self.Lacet` (.yaw (`Controller.GetControlRotation` :`self` (`self.PC`))))
  (set `self.PosOk` true)))

(event `Sauver`
(if (and (and (`self.Pret`) (not (`self.Effacee`))) (and (`KismetSystemLibrary.IsValid` (`self.Jeu`)) (`KismetSystemLibrary.IsValid` (`self.Joueur`))))
  (`self.SauverMarques`)
  (if (`/Game/Glencairn/Jeu/BP_Jeu.Fini` (`self.Jeu`))
    (if (`GameplayStatics.DoesSaveGameExist` :`SlotName` "Glencairn_Partie" :`UserIndex` 0)
      (`GameplayStatics.DeleteGameInSlot` :`SlotName` "Glencairn_Partie" :`UserIndex` 0))
    (else
      (if (and (not (`/Game/Glencairn/Jeu/BP_Jeu.EnDefi` (`self.Jeu`))) (not (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Jeu`))))
        (`self.Retenir`)
        (bind s (cast `/Game/Glencairn/Jeu/BP_Sauvegarde` (`GameplayStatics.CreateSaveGameObject` :`SaveGameClass` "/Game/Glencairn/Jeu/BP_Sauvegarde.BP_Sauvegarde_C")))
        (set `/Game/Glencairn/Jeu/BP_Sauvegarde.Sceaux` s (`/Game/Glencairn/Jeu/BP_Jeu.Sceaux` (`self.Jeu`)))
        (set `/Game/Glencairn/Jeu/BP_Sauvegarde.NbSceaux` s (`/Game/Glencairn/Jeu/BP_Jeu.NbSceaux` (`self.Jeu`)))
        (set `/Game/Glencairn/Jeu/BP_Sauvegarde.Sang` s (`/Game/Glencairn/Jeu/BP_Jeu.Sang` (`self.Jeu`)))
        (set `/Game/Glencairn/Jeu/BP_Sauvegarde.Jour` s (`/Game/Glencairn/Jeu/BP_Ciel.Jour` (`self.Ciel`)))
        (set `/Game/Glencairn/Jeu/BP_Sauvegarde.Saison` s (`/Game/Glencairn/Jeu/BP_Ciel.Saison` (`self.Ciel`)))
        (set `/Game/Glencairn/Jeu/BP_Sauvegarde.Vues` s (`/Game/Glencairn/Jeu/BP_Presentations.Vu` (`self.Pres`)))
        (set `/Game/Glencairn/Jeu/BP_Sauvegarde.Pos` s (`self.Pos`))
        (set `/Game/Glencairn/Jeu/BP_Sauvegarde.Lacet` s (`self.Lacet`))
        (set `/Game/Glencairn/Jeu/BP_Sauvegarde.PosOk` s (`self.PosOk`))
        (`GameplayStatics.SaveGameToSlot` :`SaveGameObject` s :`SlotName` "Glencairn_Partie" :`UserIndex` 0))))))

(event `Charger`
(set `self.Pret` true)
(if (`GameplayStatics.DoesSaveGameExist` :`SlotName` "Glencairn_Marques" :`UserIndex` 0)
  (bind m (cast `/Game/Glencairn/Jeu/BP_Sauvegarde` (`GameplayStatics.LoadGameFromSlot` :`SlotName` "Glencairn_Marques" :`UserIndex` 0)))
  (if (== (`KismetArrayLibrary.Array_Length` (`/Game/Glencairn/Jeu/BP_Sauvegarde.Faits` m)) 16)
    (set `/Game/Glencairn/Jeu/BP_Defis.Faits` (`self.Defis`) (`/Game/Glencairn/Jeu/BP_Sauvegarde.Faits` m))))
(if (`GameplayStatics.DoesSaveGameExist` :`SlotName` "Glencairn_Partie" :`UserIndex` 0)
  (bind s (cast `/Game/Glencairn/Jeu/BP_Sauvegarde` (`GameplayStatics.LoadGameFromSlot` :`SlotName` "Glencairn_Partie" :`UserIndex` 0)))
  (if (== (`KismetArrayLibrary.Array_Length` (`/Game/Glencairn/Jeu/BP_Sauvegarde.Sceaux` s)) 5)
    (set `/Game/Glencairn/Jeu/BP_Jeu.Sceaux` (`self.Jeu`) (`/Game/Glencairn/Jeu/BP_Sauvegarde.Sceaux` s))
    (set `/Game/Glencairn/Jeu/BP_Jeu.NbSceaux` (`self.Jeu`) (`/Game/Glencairn/Jeu/BP_Sauvegarde.NbSceaux` s)))
  (set `/Game/Glencairn/Jeu/BP_Jeu.Sang` (`self.Jeu`) (`KismetMathLibrary.FMax` 40.0 (`/Game/Glencairn/Jeu/BP_Sauvegarde.Sang` s)))
  (set `/Game/Glencairn/Jeu/BP_Ciel.Jour` (`self.Ciel`) (`/Game/Glencairn/Jeu/BP_Sauvegarde.Jour` s))
  (set `/Game/Glencairn/Jeu/BP_Ciel.Saison` (`self.Ciel`) (`/Game/Glencairn/Jeu/BP_Sauvegarde.Saison` s))
  (`/Game/Glencairn/Jeu/BP_Ciel.TirerMeteo` :`self` (`self.Ciel`))
  (if (== (`KismetArrayLibrary.Array_Length` (`/Game/Glencairn/Jeu/BP_Sauvegarde.Vues` s)) 17)
    (set `/Game/Glencairn/Jeu/BP_Presentations.Vu` (`self.Pres`) (`/Game/Glencairn/Jeu/BP_Sauvegarde.Vues` s)))
  (`self.Gardes`)
  (set `self.Pos` (`/Game/Glencairn/Jeu/BP_Sauvegarde.Pos` s))
  (set `self.Lacet` (`/Game/Glencairn/Jeu/BP_Sauvegarde.Lacet` s))
  (set `self.PosOk` (`/Game/Glencairn/Jeu/BP_Sauvegarde.PosOk` s))
  (if (and (`self.PosOk`) (or (> (`KismetMathLibrary.Vector_Distance2D` (`self.Pos`) (`KismetMathLibrary.MakeVector` 0.0 1800.0 0.0)) 450.0) (> (.z (`self.Pos`)) 300.0)))
    (set `/Game/Glencairn/Jeu/BP_Reveil.Debut` (`self.Reveil`) -1.0)
    (`Actor.K2_SetActorLocation` (+ (`self.Pos`) (`KismetMathLibrary.MakeVector` 0.0 0.0 4.0)) false true :`self` (`self.Joueur`))
    (`Controller.SetControlRotation` (`KismetMathLibrary.MakeRotator` :`Pitch` -10.0 :`Yaw` (`self.Lacet`)) :`self` (`self.PC`)))
  (`/Game/Glencairn/Jeu/BP_Jeu.Dire` (`KismetStringLibrary.Concat_StrStr` "Bon retour, Comte. Sceaux retrouvés : " (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`/Game/Glencairn/Jeu/BP_Jeu.NbSceaux` (`self.Jeu`))) "/5.   (N deux fois : nouvelle partie)")) 8.0 :`self` (`self.Jeu`))))

(event `Gardes`
(if (`|GetArrayItem` (`/Game/Glencairn/Jeu/BP_Jeu.Sceaux` (`self.Jeu`)) 2)
  (for g (range 3)
    (`/Game/Glencairn/Jeu/BP_Jeu.Jouer` g (`/Game/Glencairn/Jeu/BP_Jeu.AnimMort` (`self.Jeu`)) false :`self` (`self.Jeu`))
    (`KismetArrayLibrary.Array_Set` (`/Game/Glencairn/Jeu/BP_Jeu.GMort` (`self.Jeu`)) g true)
    (`Actor.SetActorHiddenInGame` true :`self` (`|GetArrayItem` (`/Game/Glencairn/Jeu/BP_Jeu.Cones` (`self.Jeu`)) g)))))

(event `Nouvelle`
(if (> (`self.TNouvelle`) 0.0)
  (`self.SauverMarques`)
  (set `self.Effacee` true)
  (if (`GameplayStatics.DoesSaveGameExist` :`SlotName` "Glencairn_Partie" :`UserIndex` 0)
    (`GameplayStatics.DeleteGameInSlot` :`SlotName` "Glencairn_Partie" :`UserIndex` 0))
  (`GameplayStatics.OpenLevel` :`LevelName` (`GameplayStatics.GetCurrentLevelName` true))
  (else
    (set `self.TNouvelle` 4.0)
    (`/Game/Glencairn/Jeu/BP_Jeu.Dire` "Appuyez encore sur N pour effacer la partie et recommencer (les défis réussis sont gardés)." 4.0 :`self` (`self.Jeu`)))))

(event `Basculer`
(set `self.MapMode` (`KismetMathLibrary.Percent_IntInt` (+ (`self.MapMode`) 1) 3)))

(event `self.ReceiveBeginPlay`
  (set `self.Joueur` (cast `Character` (`GameplayStatics.GetPlayerCharacter` 0)))
  (set `self.PC` (`GameplayStatics.GetPlayerController` 0))
  (set `self.Jeu` (cast `/Game/Glencairn/Jeu/BP_Jeu` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Jeu.BP_Jeu_C")))
  (set `self.Ciel` (cast `/Game/Glencairn/Jeu/BP_Ciel` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Ciel.BP_Ciel_C")))
  (set `self.Pres` (cast `/Game/Glencairn/Jeu/BP_Presentations` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Presentations.BP_Presentations_C")))
  (set `self.Reveil` (cast `/Game/Glencairn/Jeu/BP_Reveil` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Reveil.BP_Reveil_C")))
  (set `self.Defis` (cast `/Game/Glencairn/Jeu/BP_Defis` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Defis.BP_Defis_C")))
  (set `self.Pret` false)
  (set `self.Effacee` false)
  (set `self.TSauve` 5.0))

(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` (`self.Joueur`)) (`KismetSystemLibrary.IsValid` (`self.Jeu`)) (`KismetSystemLibrary.IsValid` (`self.Ciel`)))
    (if (`self.Pret`)
      (set `self.TNouvelle` (- (`self.TNouvelle`) DeltaSeconds))
      (set `self.TSauve` (- (`self.TSauve`) DeltaSeconds))
      (if (<= (`self.TSauve`) 0.0)
        (set `self.TSauve` 5.0)
        (`self.Sauver`))
      (else
        (`self.Charger`)))))

(event `self.ReceiveEndPlay` (params (EndPlayReason))
  (`self.Sauver`))

(event `Key|Tab` :consume false (:`Pressed` (`self.Basculer`)))

(event `Key|P` :consume false (:`Pressed` (if (and (not (`/Game/Glencairn/Jeu/BP_Jeu.EnDefi` (`self.Jeu`))) (not (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` (`self.Jeu`))))
  (`self.Sauver`)
  (`/Game/Glencairn/Jeu/BP_Jeu.Dire` "Partie sauvegardée." 2.0 :`self` (`self.Jeu`)))))

(event `Key|N` :consume false (:`Pressed` (`self.Nouvelle`)))
