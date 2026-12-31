# Les sons et la musique de la première version : ce Blueprint observe la partie et joue ce qu'il faut. python3 BP_Sons.py > BP_Sons.dsl
# Il ne modifie rien dans les autres Blueprints. Volumes, portées et cadences viennent de src/sons.js.
from commun import E, nommer_cibles

JEU, CIEL, ORGUE = '/Game/Glencairn/Jeu/BP_Jeu', '/Game/Glencairn/Jeu/BP_Ciel', '/Game/Glencairn/Jeu/BP_Orgue'
FAUNE = '/Game/Glencairn/Jeu/BP_Faune'
graphes, entrees = [], []
def ev(nom, corps, params=''):
    graphes.append(f'(event `{nom}`' + (f' (params {params})' if params else '') + '\n' + corps + ')')
def mettre(var, val):
    return f'(set `self.{var}` {val})'
def lire(v):
    return f'(`{JEU}.{v}` $Maitre)'
def jouer(son, volume, vitesse='(%hasard 0.94 1.06)'):
    return f'(`GameplayStatics.PlaySound2D` :`Sound` {son} :`VolumeMultiplier` {volume} :`PitchMultiplier` {vitesse})'
def au_loin(son, volume):  # joué en $Ici, quelque part à environ 40 m du Comte
    return f'(`GameplayStatics.PlaySoundAtLocation` :`Sound` {son} :`Location` $Ici :`VolumeMultiplier` {volume} :`PitchMultiplier` (%hasard 0.94 1.06) :`AttenuationSettings` $Lointain)'
def alea(tableau, n):
    return f'${tableau}[(%hasardi 0 {n - 1})]'
def boucle(comp, voulu, vitesse):  # une ambiance en boucle qui glisse vers le volume voulu
    return f'''{mettre("V" + comp, f"(+ $V{comp} (* (- {voulu} $V{comp}) (%min 1.0 (* dt {vitesse}))))")}
  (`AudioComponent.SetVolumeMultiplier` :`self` ${comp} :`NewVolumeMultiplier` (%max 0.001 $V{comp}))'''

# ---------------------------------------------------------------- ce qui vit en permanence
# le Comte est dehors hors des murs du château (et dans la cour, à ciel ouvert, pour le vent seulement)
ev('Ambiances', f'''(bind p (%pos $Joueur))
  (bind dehors (or (> (%abs (.x p)) 3100.0) (< (.y p) -2800.0) (> (.y p) 2200.0) (> (.z p) 1200.0)))
  (bind air (or dehors (== {lire("Piece")} 5)))
  (bind chauve {lire("Chauve")})
  (bind film {lire("Film")})
  (bind cine {lire("Presentation")})
  (bind musique_orgue (`{ORGUE}.Joue` $Orgue))
  (bind haut (select `bool` chauve :`false` 0.0 :`true` (%clamp (/ (.z p) 2500.0) 0.0 1.0)))
  (bind alerte (and (== {lire("Piece")} 3) (or (> (`|GetArrayItem` {lire("GAlerte")} 0) 0.02) (> (`|GetArrayItem` {lire("GAlerte")} 1) 0.02) (> (`|GetArrayItem` {lire("GAlerte")} 2) 0.02))))
  (bind traque (or alerte (`{FAUNE}.Traque` $Faune)))
  {mettre("Danger", "(select `bool` traque :`false` (%max 0.0 (- $Danger dt)) :`true` 4.0)")}
  (bind couvert (select `bool` cine :`false` 1.0 :`true` 0.45))
  (bind muet (select `bool` (or film musique_orgue) :`false` 1.0 :`true` 0.0))
  (bind gm (* couvert muet))
  {boucle("Nuit", "(* gm (select `bool` (> $Danger 0.0) :`false` 0.34 :`true` 0.0))", "(select `bool` (> $Danger 0.0) :`false` 0.9 :`true` 2.5)")}
  {boucle("Traque", "(* gm (select `bool` (> $Danger 0.0) :`false` 0.0 :`true` 0.42))", "(select `bool` (> $Danger 0.0) :`false` 0.8 :`true` 3.0)")}
  {boucle("Vent", "(* muet (select `bool` air :`false` 0.1 :`true` (+ 0.16 (* haut 0.4))))", "1.5")}
  {boucle("Grillons", "(* muet (select `bool` air :`false` 0.02 :`true` (* 0.16 (- 1.0 haut))))", "1.5")}
  (`AudioComponent.SetLowPassFilterEnabled` :`self` $Vent :`InLowPassFilterEnabled` (not air))
  (`AudioComponent.SetLowPassFilterFrequency` :`self` $Vent :`InLowPassFilterFrequency` 420.0)
  {mettre("TFeu", "(- $TFeu dt)")}
  (if (<= $TFeu 0.0)
    {mettre("TFeu", "0.25")}
    {mettre("DFeu", "9000.0")}
    (for i (range 150)
      (if (< i (%len $Feux))
        {mettre("DFeu", "(%min $DFeu (`KismetMathLibrary.Vector_Distance` $Feux[i] p))")})))
  {mettre("DFeu", f"(%min $DFeu (+ (`{FAUNE}.DTorche` $Faune) 100.0))")}
  {boucle("Feu", "(* muet (* 0.5 (`KismetMathLibrary.MultiplyMultiply_FloatFloat` (%max 0.0 (- 1.0 (/ $DFeu 900.0))) 1.5)))", "4.0")}''', '(dt :type Float)')

# ---------------------------------------------------------------- les pas, les ailes, le cœur et la nuit au loin
ev('Corps', f'''(bind p (%pos $Joueur))
  (bind dehors (or (> (%abs (.x p)) 3100.0) (< (.y p) -2800.0) (> (.y p) 2200.0) (> (.z p) 1200.0)))
  (bind chauve {lire("Chauve")})
  (bind vit (`KismetMathLibrary.VSizeXY` (`Actor.GetVelocity` :`self` $Joueur)))
  (bind sol (`NavMovementComponent.IsMovingOnGround` :`self` (`Character.CharacterMovement` $Joueur)))
  (if chauve
    {mettre("TAiles", "(- $TAiles dt)")}
    (if (<= $TAiles 0.0)
      {mettre("TAiles", "1.35")}
      {jouer("$Ailes", "0.35")})
    (elif (and sol (> vit 60.0))
      {mettre("Pas", "(+ $Pas (* vit dt))")}
      (if (> $Pas 140.0)
        {mettre("Pas", "0.0")}
        (if dehors
          {jouer(alea("Herbes", 4), "(select `bool` (> vit 450.0) :`false` 0.3 :`true` 0.45)")}
          (if (and (> vit 450.0) (< (%hasard 0.0 1.0) 0.08))
            {jouer("$Branche", "0.35")})
          (else
            {jouer(alea("Pierres", 4), "(select `bool` (> vit 450.0) :`false` 0.22 :`true` 0.33)")})))
      (else
        {mettre("Pas", "110.0")})))
  (if (and (< {lire("Sang")} 30.0) (not {lire("Presentation")}))
    {mettre("TCoeur", "(- $TCoeur dt)")}
    (if (<= $TCoeur 0.0)
      {mettre("TCoeur", f"(+ 0.75 (/ (%max 0.0 {lire('Sang')}) 50.0))")}
      {jouer("$Coeur", "0.7", "1.0")}))
  {mettre("TLoin", "(- $TLoin dt)")}
  (if (and (<= $TLoin 0.0) (not {lire("Film")}))
    {mettre("TLoin", "(%hasard 9.0 22.0)")}
    (bind cap (%hasard 0.0 360.0))
    {mettre("Ici", "(+ p (%vec (* (%cos cap) 4000.0) (* (%sin cap) 4000.0) 200.0))")}
    (bind r (%hasard 0.0 1.0))
    (if dehors
      (if (< r 0.35)
        {au_loin(alea("Loups", 2), "0.7")}
        (else
          {au_loin(alea("Chouettes", 2), "0.55")}))
      (elif (< r 0.3)
        {au_loin("$Corbeau", "0.5")}
        (elif (< r 0.5)
          {jouer("$Tonnerre", "0.2", "0.7")}
          (elif (< r 0.7)
            {au_loin(alea("Loups", 2), "0.3")})))))''', '(dt :type Float)')

# ---------------------------------------------------------------- ce qui arrive : on compare à l'image précédente
ev('Evenements', f'''(bind sang {lire("Sang")})
  (bind sceaux {lire("NbSceaux")})
  (bind chauve {lire("Chauve")})
  (bind rats {lire("CavePris")})
  (bind anneaux {lire("AnneauxPris")})
  (bind gardes (+ (select `bool` (`|GetArrayItem` {lire("GMort")} 0) :`false` 0 :`true` 1) (select `bool` (`|GetArrayItem` {lire("GMort")} 1) :`false` 0 :`true` 1) (select `bool` (`|GetArrayItem` {lire("GMort")} 2) :`false` 0 :`true` 1)))
  (bind p (%pos $Joueur))
  (bind dehors (or (> (%abs (.x p)) 3100.0) (< (.y p) -2800.0) (> (.y p) 2200.0)))
  (bind gain (- sang $AvantSang))
  (if (> sceaux $AvantSceaux)
    {jouer("$Glas", "0.24", "0.9")}
    {mettre("Accord", "0")}
    {mettre("TAccord", "0.15")})
  (if (< $Accord 4)
    {mettre("TAccord", "(- $TAccord dt)")}
    (if (<= $TAccord 0.0)
      {jouer("$Notes[$Accord]", "0.3", "1.0")  }
      {mettre("Accord", "(+ $Accord 1)")}
      {mettre("TAccord", "0.16")}))
  (if (or (> rats $AvantRats) (> gardes $AvantGardes))
    {jouer(alea("Morsures", 2), "0.7")}
    {jouer("$Boire", "0.8", "1.0")}
    (elif (> anneaux $AvantAnneaux)
      {jouer("$Cloche", "0.3", "1.7")}
      (elif (and (> gain 15.0) (and (== sceaux $AvantSceaux) (> $AvantSang 0.0)))
        {jouer("$Boire", "0.8", "0.85")})))
  (if (< gain -8.0)
    {jouer(alea("Coups", 2), "0.8")}
    {jouer(alea("Souffles", 2), "0.4", "0.85")})
  (if (and (!= chauve $AvantChauve) (not chauve))
    {jouer(alea("Souffles", 2), "0.6")})
  (if (and chauve (not $AvantChauve))
    {jouer("$Envol", "0.5")}
    {jouer("$Siffle", "0.3", "0.7")})
  (if (and (!= dehors $AvantDehors) (not chauve))
    {jouer("$Grille", "0.35")})
  {mettre("TBrule", "(- $TBrule dt)")}
  (if (and (== {lire("Piece")} 4) (and (< gain -0.05) (> gain -8.0)))
    (if (and (not chauve) (<= $TBrule 0.0))
      {mettre("TBrule", "0.6")}
      {jouer("$Brule", "0.4")}))
  (for i (range 4)
    (bind e (`|GetArrayItem` {lire("Eclats")} i))
    (if (> e (+ $AvantEclats[i] 0.1))
      {jouer("$Notes[i]", "0.55", "1.0")})
    (%set $AvantEclats i e))
  (bind alerte (> $Danger 3.5))
  (if (and alerte (not $AvantAlerte))
    {jouer("$Lame", "0.5")})
  {mettre("AvantAlerte", "alerte")}
  {mettre("AvantSang", "sang")}
  {mettre("AvantSceaux", "sceaux")}
  {mettre("AvantChauve", "chauve")}
  {mettre("AvantRats", "rats")}
  {mettre("AvantAnneaux", "anneaux")}
  {mettre("AvantGardes", "gardes")}
  {mettre("AvantDehors", "dehors")}''', '(dt :type Float)')

entrees.append(E(f'''(event `self.ReceiveBeginPlay`
  {mettre("Joueur", "(cast `Character` (`GameplayStatics.GetPlayerCharacter` 0))")}
  {mettre("Maitre", f'(cast `{JEU}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{JEU}.BP_Jeu_C"))')}
  {mettre("Orgue", f'(cast `{ORGUE}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{ORGUE}.BP_Orgue_C"))')}
  {mettre("Faune", f'(cast `{FAUNE}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{FAUNE}.BP_Faune_C"))')}
  {mettre("Accord", "4")}
  {mettre("TLoin", "12.0")}
  {mettre("AvantSang", "100.0")}
  {mettre("Nuit", '(`GameplayStatics.SpawnSound2D` :`Sound` $SonNuit :`VolumeMultiplier` 0.001)')}
  {mettre("Traque", '(`GameplayStatics.SpawnSound2D` :`Sound` $SonTraque :`VolumeMultiplier` 0.001)')}
  {mettre("Vent", '(`GameplayStatics.SpawnSound2D` :`Sound` $SonVent :`VolumeMultiplier` 0.001)')}
  {mettre("Grillons", '(`GameplayStatics.SpawnSound2D` :`Sound` $SonGrillons :`VolumeMultiplier` 0.001)')}
  {mettre("Feu", '(`GameplayStatics.SpawnSound2D` :`Sound` $SonFeu :`VolumeMultiplier` 0.001)')})'''))
entrees.append(E(f'''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Joueur) (`KismetSystemLibrary.IsValid` $Maitre))
    (`self.Ambiances` DeltaSeconds)
    (`self.Corps` DeltaSeconds)
    (`self.Evenements` DeltaSeconds)))'''))

print(nommer_cibles('\n\n'.join([E(g) for g in graphes] + entrees)))
