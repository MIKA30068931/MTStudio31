# Les voix des personnages (générées à l'avance avec ElevenLabs) : quand une réplique s'affiche à l'écran, sa voix
# est jouée. Cles[k] est un morceau de la réplique, Sons[k] son enregistrement. Aucun appel à un service pendant le jeu.
# python3 BP_Voix.py > BP_Voix.dsl
from commun import E, nommer_cibles

D = '/Game/Glencairn/Jeu'
JEU, DEFIS = f'{D}/BP_Jeu', f'{D}/BP_Defis'

def chercher(nom):
    return f'(cast `{D}/BP_{nom}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{D}/BP_{nom}.BP_{nom}_C"))'

graphes = [
    f'''(event `self.ReceiveBeginPlay`
  (set `self.Jeu` {chercher('Jeu')})
  (set `self.Defis` {chercher('Defis')}))''',
    f'''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Jeu) (`KismetSystemLibrary.IsValid` $Defis))
    (bind msg (select `bool` (> (`{JEU}.TMsg` $Jeu) 0.0) :`false` "" :`true` (`{JEU}.Msg` $Jeu)))
    (if (`KismetStringLibrary.NotEqual_StrStr` msg $DernierMsg)
      (set `self.DernierMsg` msg)
      (`self.Dit` $DernierMsg))
    (bind question (select `bool` (`{DEFIS}.QOuvert` $Defis) :`false` "" :`true` (`{DEFIS}.QTexte` $Defis)))
    (if (`KismetStringLibrary.NotEqual_StrStr` question $DerniereQ)
      (set `self.DerniereQ` question)
      (`self.Dit` $DerniereQ))))''',
    '''(event `Dit` (params (Replique :type String))
  (for k (range (%len $Cles))
    (if (`KismetStringLibrary.Contains` Replique $Cles[k])
      (`GameplayStatics.PlaySound2D` :`Sound` $Sons[k] :`VolumeMultiplier` 1.0))))''',
]
print(nommer_cibles('\n\n'.join(E(g) for g in graphes)))
