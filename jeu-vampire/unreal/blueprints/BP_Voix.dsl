(event `self.ReceiveBeginPlay`
  (set `self.Jeu` (cast `/Game/Glencairn/Jeu/BP_Jeu` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Jeu.BP_Jeu_C")))
  (set `self.Defis` (cast `/Game/Glencairn/Jeu/BP_Defis` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Game/Glencairn/Jeu/BP_Defis.BP_Defis_C"))))

(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` (`self.Jeu`)) (`KismetSystemLibrary.IsValid` (`self.Defis`)))
    (bind msg (select `bool` (> (`/Game/Glencairn/Jeu/BP_Jeu.TMsg` (`self.Jeu`)) 0.0) :`false` "" :`true` (`/Game/Glencairn/Jeu/BP_Jeu.Msg` (`self.Jeu`))))
    (if (`KismetStringLibrary.NotEqual_StrStr` msg (`self.DernierMsg`))
      (set `self.DernierMsg` msg)
      (`self.Dit` (`self.DernierMsg`)))
    (bind question (select `bool` (`/Game/Glencairn/Jeu/BP_Defis.QOuvert` (`self.Defis`)) :`false` "" :`true` (`/Game/Glencairn/Jeu/BP_Defis.QTexte` (`self.Defis`))))
    (if (`KismetStringLibrary.NotEqual_StrStr` question (`self.DerniereQ`))
      (set `self.DerniereQ` question)
      (`self.Dit` (`self.DerniereQ`)))))

(event `Dit` (params (Replique :type String))
  (for k (range (`KismetArrayLibrary.Array_Length` (`self.Cles`)))
    (if (`KismetStringLibrary.Contains` Replique (`|GetArrayItem` (`self.Cles`) k))
      (`GameplayStatics.PlaySound2D` :`Sound` (`|GetArrayItem` (`self.Sons`) k) :`VolumeMultiplier` 1.0))))
