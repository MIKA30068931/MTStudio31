# Le ciel de Glencairn : horloge, jour et nuit, saisons, météo, et le sommeil du vampire. python3 BP_Ciel.py > BP_Ciel.dsl
from commun import E, cat, nommer_cibles

JEU = '/Game/Glencairn/Jeu/BP_Jeu'
graphes, entrees = [], []
def ev(nom, corps, params=''):
    graphes.append(f'(event `{nom}`' + (f' (params {params})' if params else '') + '\n' + corps + ')')
def mettre(var, val):
    return f'(set `self.{var}` {val})'
def lire(v):
    return f'(`{JEU}.{v}` $Maitre)'
def poser(v, val):
    return f'(set `{JEU}.{v}` $Maitre {val})'
def dire(texte, duree=4.0):
    return f'(`{JEU}.Dire` $Maitre {texte} {duree})'
def tableau(var, vals):
    return mettre(var, '(`|MakeArray` ' + ' '.join(vals) + ')')

J = '(%pos $Joueur)'
JOUR = '(and (>= $Heure $Levers[$Saison]) (< $Heure $Couchers[$Saison]))'
MOUV = '(`Character.CharacterMovement` $Joueur)'
MESH = '(`Character.Mesh` $Joueur)'
FONDU = '(`PlayerCameraManager.StartCameraFade` {de} {vers} {duree} (struct :`A` 1.0) false {tenir} :`self` (`GameplayStatics.GetPlayerCameraManager` 0))'

ev('Initialiser', '\n'.join([
    tableau('Levers', ['6.5', '5.0', '7.5', '8.5']), tableau('Couchers', ['20.0', '21.5', '18.5', '17.0']), tableau('Hauteurs', ['48.0', '62.0', '36.0', '24.0']),
    tableau('SeuilClair', ['0.45', '0.8', '0.3', '0.3']), tableau('SeuilBrume', ['0.6', '0.85', '0.6', '0.45']),
    tableau('NomsSaisons', ['"Printemps"', '"Été"', '"Automne"', '"Hiver"']), tableau('NomsMeteo', ['"Ciel clair"', '"Brume"', '"Pluie"', '"Neige"'])]))

ev('TirerMeteo', f'''(bind r (%hasard 0.0 1.0))
(bind eau (select `bool` (== $Saison 3) :`false` 2 :`true` 3))
(bind autre (select `bool` (< r $SeuilBrume[$Saison]) :`false` eau :`true` 1))
{mettre("Meteo", "(select `bool` (< r $SeuilClair[$Saison]) :`false` autre :`true` 0)")}
{mettre("TMeteo", "(%hasard 2.0 5.0)")}''')

ev('SaisonSuivante', f'''{mettre("Saison", "(mod (+ $Saison 1) 4)")}
(`self.TirerMeteo`)
{dire(cat('"Saison : "', '$NomsSaisons[$Saison]'), 4.0)}''')

ev('AvancerTemps', f'''(if (not $Dort)
  (if $HeureReelle
    (bind maintenant (`KismetMathLibrary.Now`))
    {mettre("Heure", "(+ (* 1.0 (`KismetMathLibrary.GetHour` maintenant)) (/ (`KismetMathLibrary.GetMinute` maintenant) 60.0))")}
    (else
      {mettre("Heure", "(+ $Heure (/ dt (select `bool` $Accelere :`false` 60.0 :`true` 3.0)))")}
      (if (>= $Heure 24.0)
        {mettre("Heure", "(- $Heure 24.0)")}
        {mettre("Jour", "(+ $Jour 1)")}
        (if (== (mod (- $Jour 1) 3) 0)
          (`self.SaisonSuivante`))))))''', '(dt :type Float)')

ev('MajMeteo', f'''(if (not $Dort)
  {mettre("TMeteo", "(- $TMeteo (/ dt (select `bool` $Accelere :`false` 60.0 :`true` 3.0)))")}
  (if (<= $TMeteo 0.0)
    (`self.TirerMeteo`)))
(bind pluie (select `bool` (== $Meteo 2) :`false` 0.0 :`true` 1.0))
(bind hiver (select `bool` (== $Saison 3) :`false` 0.0 :`true` 1.0))
(bind k (%min 1.0 (* dt 0.25)))
{mettre("Mouille", "(+ $Mouille (* (- pluie $Mouille) k))")}
{mettre("Neige", "(+ $Neige (* (- hiver $Neige) k))")}
(`KismetMaterialLibrary.SetScalarParameterValue` $MPC "Mouille" $Mouille)
(`KismetMaterialLibrary.SetScalarParameterValue` $MPC "Neige" $Neige)
(`KismetMaterialLibrary.SetScalarParameterValue` $MPC "Clarte" (select `bool` {JOUR} :`false` 0.3 :`true` 1.0))''', '(dt :type Float)')

ev('MajAstre', f'''(bind lever $Levers[$Saison])
(bind coucher $Couchers[$Saison])
(bind jour {JOUR})
(bind depuis (+ $Heure (select `bool` (< $Heure lever) :`false` (- 0.0 coucher) :`true` (- 24.0 coucher))))
(bind t (select `bool` jour :`false` (/ depuis (+ (- 24.0 coucher) lever)) :`true` (/ (- $Heure lever) (- coucher lever))))
(bind arc (%sin (* t 180.0)))
(bind force (%clamp (* arc 4.0) 0.0 1.0))
(bind ciel (select `bool` (== $Meteo 0) :`false` 0.45 :`true` 1.0))
(bind elev (+ 4.0 (* arc (select `bool` jour :`false` 40.0 :`true` $Hauteurs[$Saison]))))
(%tourner $Astre (%rot :`Pitch` (- 0.0 elev) :`Yaw` (- (* t 180.0) 150.0)))
(bind blanc (%clamp (* arc 2.0) 0.0 1.0))
(`LightComponent.SetIntensity` (select `bool` jour :`false` (* 4.8 (%clamp (* arc 5.0) 0.3 1.0)) :`true` (* ciel (+ 1.5 (* 5.0 force)))) :`self` $AstreC)
(bind teinte (select `bool` jour :`false` (`KismetMathLibrary.MakeColor` 0.45 0.58 1.0 1.0) :`true` (`KismetMathLibrary.MakeColor` 1.0 (+ 0.55 (* 0.4 blanc)) (+ 0.28 (* 0.6 blanc)) 1.0)))
(`LightComponent.SetLightColor` teinte :`self` $AstreC)
(`SkyLightComponent.SetIntensity` (select `bool` jour :`false` 3.8 :`true` (- 3.8 (* 2.8 force))) :`self` $AmbianceC)
(bind brouillard (select `bool` (== $Meteo 1) :`false` (select `bool` (== $Meteo 0) :`false` 0.035 :`true` 0.012) :`true` 0.07))
(`ExponentialHeightFogComponent.SetFogDensity` brouillard :`self` $BrumeC)''')

ev('MajParticules', f'''{mettre("TempsP", "(+ $TempsP dt)")}
(bind p {J})
(bind dedans (and (<= (%abs (.x p)) 3000.0) (>= (.y p) -2700.0) (<= (.y p) 2100.0) (< (.z p) 1150.0)))
(bind cour (and (>= (.x p) 1200.0) (<= (.x p) 3000.0) (<= (.y p) -900.0) (>= (.y p) -2700.0)))
{mettre("Dehors", "(or (not dedans) cour)")}
(`SceneComponent.SetVisibility` (and $Dehors (== $Meteo 2)) false :`self` $Pluie)
(`SceneComponent.SetVisibility` (and $Dehors (== $Meteo 3)) false :`self` $Flocons)
(bind chute (`KismetMathLibrary.Percent_FloatFloat` (* $TempsP 1200.0) 900.0))
(bind lent (`KismetMathLibrary.Percent_FloatFloat` (* $TempsP 120.0) 900.0))
(`SceneComponent.K2_SetWorldLocation` (+ p (%vec 0.0 0.0 (- -300.0 chute))) false false :`self` $Pluie)
(`SceneComponent.K2_SetWorldLocation` (+ p (%vec (* (%sin (* $TempsP 50.0)) 40.0) (* (%cos (* $TempsP 37.0)) 40.0) (- -300.0 lent))) false false :`self` $Flocons)''', '(dt :type Float)')

ev('Coucher', f'''{mettre("Dort", "true")}
{mettre("TDort", "0.0")}
(if {lire("Chauve")}
  (`{JEU}.Transformer` :`self` $Maitre))
(`CharacterMovementComponent.SetMovementMode` :`self` {MOUV} :`NewMovementMode` "MOVE_None")
(%goto $Joueur (%vec 0.0 1800.0 (+ $ZCercueil 100.0)))
(`Controller.SetControlRotation` (%rot :`Pitch` -35.0 :`Yaw` 90.0) :`self` $PC)
(`SceneComponent.K2_SetWorldLocationAndRotation` (%vec 0.0 1715.0 (+ $ZCercueil 16.0)) $RotCouche false false :`self` {MESH})
{FONDU.format(de='0.0', vers='1.0', duree='4.0', tenir='true')}
{dire('"Le Comte s’allonge dans son cercueil… Il dormira jusqu’à la nuit."', 4.0)}''')

ev('Reveil', f'''{mettre("Dort", "false")}
{mettre("HeureReelle", "false")}
{mettre("Heure", "(+ $Couchers[$Saison] 0.25)")}
{mettre("Soleil", "0.0")}
(`SceneComponent.K2_SetRelativeLocationAndRotation` $PosMesh $RotMesh false false :`self` {MESH})
(%goto $Joueur (0 1500 100))
(`CharacterMovementComponent.SetMovementMode` :`self` {MOUV} :`NewMovementMode` "MOVE_Walking")
{poser("Sang", f"(%max 70.0 {lire('Sang')})")}
{FONDU.format(de='1.0', vers='0.0', duree='2.5', tenir='false')}
{dire('"La nuit tombe. Le Comte s’éveille."', 5.0)}''')

ev('MajSoleil', f'''(if $Dort
  {mettre("TDort", "(+ $TDort dt)")}
  (if (> $TDort 4.5)
    (`self.Reveil`))
  (elif {JOUR}
    (if (not $JourVu)
      {mettre("JourVu", "true")}
      {mettre("Soleil", "0.0")}
      {dire('"Le soleil se lève ! Allez vous coucher : E devant votre cercueil, dans la crypte."', 8.0)})
    {mettre("Soleil", "(+ $Soleil dt)")}
    (if $Dehors
      {poser("Sang", f"(- {lire('Sang')} (* 9.0 dt))")}
      {poser("Voile", "0.07")}
      {dire('"Le soleil vous consume ! Mettez-vous à l’abri !"', 0.5)})
    (if (or (> $Soleil 45.0) (< {lire("Sang")} 8.0))
      (`self.Coucher`))
    (else
      {mettre("JourVu", "false")}
      (if (and (>= $Heure (- $Levers[$Saison] 1.0)) (< $Heure $Levers[$Saison]))
        (if (not $Averti)
          {mettre("Averti", "true")}
          {dire('"L’aube approche… rejoignez votre cercueil."', 6.0)})
        (else
          {mettre("Averti", "false")})))))''', '(dt :type Float)')

ev('MajAffichage', f'''(bind h (`KismetMathLibrary.FTrunc` $Heure))
(bind m (`KismetMathLibrary.FTrunc` (* 60.0 (- $Heure h))))
(bind zero (select `bool` (< m 10) :`false` "" :`true` "0"))
{poser("HudCiel", cat('"Jour "', '(%str $Jour)', '"  -  "', '$NomsSaisons[$Saison]', '"  -  "', '(%str h)', '" h "', 'zero', '(%str m)', '"  -  "', '$NomsMeteo[$Meteo]', '(select `bool` $Accelere :`false` "" :`true` "  (temps accéléré)")', '(select `bool` $HeureReelle :`false` "" :`true` "  (heure du PC)")'))}
{poser("EstJour", JOUR)}''')

entrees.append(E(f'''(event `self.ReceiveBeginPlay`
  (`self.Initialiser`)
  {mettre("Joueur", "(cast `Character` (`GameplayStatics.GetPlayerCharacter` 0))")}
  {mettre("PC", "(`GameplayStatics.GetPlayerController` 0)")}
  {mettre("Maitre", f'(cast `{JEU}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{JEU}.BP_Jeu_C"))')}
  {mettre("AstreC", '(cast `DirectionalLightComponent` (`Actor.GetComponentByClass` "/Script/Engine.DirectionalLightComponent" :`self` $Astre))')}
  {mettre("AmbianceC", '(cast `SkyLightComponent` (`Actor.GetComponentByClass` "/Script/Engine.SkyLightComponent" :`self` $Ambiance))')}
  {mettre("BrumeC", '(cast `ExponentialHeightFogComponent` (`Actor.GetComponentByClass` "/Script/Engine.ExponentialHeightFogComponent" :`self` $BrumeA))')}
  {mettre("PosMesh", "(`SceneComponent.RelativeLocation` (`Character.Mesh` $Joueur))")}
  {mettre("RotMesh", "(`SceneComponent.RelativeRotation` (`Character.Mesh` $Joueur))")}
  (bind mois (`KismetMathLibrary.GetMonth` (`KismetMathLibrary.Now`)))
  {mettre("Saison", "(select `bool` (and (>= mois 3) (<= mois 11)) :`false` 3 :`true` (/ (- mois 3) 3))")}
  {mettre("Heure", "21.5")}
  {mettre("Jour", "1")}
  (`self.TirerMeteo`)
  (for i (range 450)
    (bind x (%hasard -900.0 900.0))
    (bind y (%hasard -900.0 900.0))
    (bind z (%hasard 0.0 900.0))
    (bind tour (%hasard 0.0 180.0))
    (`InstancedStaticMeshComponent.AddInstance` (`KismetMathLibrary.MakeTransform` (%vec x y z) (%rot :`Pitch` 90.0 :`Yaw` tour) (0.45 0.012 1.0)) false :`self` $Pluie)
    (`InstancedStaticMeshComponent.AddInstance` (`KismetMathLibrary.MakeTransform` (%vec x y (+ z 900.0)) (%rot :`Pitch` 90.0 :`Yaw` tour) (0.45 0.012 1.0)) false :`self` $Pluie)
    (`InstancedStaticMeshComponent.AddInstance` (`KismetMathLibrary.MakeTransform` (%vec y x z) (%rot :`Pitch` 60.0 :`Yaw` (* tour 2.0)) (0.04 0.04 1.0)) false :`self` $Flocons)
    (`InstancedStaticMeshComponent.AddInstance` (`KismetMathLibrary.MakeTransform` (%vec y x (+ z 900.0)) (%rot :`Pitch` 60.0 :`Yaw` (* tour 2.0)) (0.04 0.04 1.0)) false :`self` $Flocons)))'''))
entrees.append(E('''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Joueur) (`KismetSystemLibrary.IsValid` $Maitre))
    (if (not (`/Game/Glencairn/Jeu/BP_Jeu.EnDefi` $Maitre))
      (`self.AvancerTemps` DeltaSeconds))
    (`self.MajParticules` DeltaSeconds)
    (`self.MajMeteo` DeltaSeconds)
    (`self.MajAstre`)
    (if (and (not (`/Game/Glencairn/Jeu/BP_Jeu.Presentation` $Maitre)) (not (`/Game/Glencairn/Jeu/BP_Jeu.EnDefi` $Maitre)))
      (`self.MajSoleil` DeltaSeconds))
    (`self.MajAffichage`)))'''))
entrees.append(E(f'''(event `Key|E` :consume false (:`Pressed`
  (bind j {J})
  (if (and {JOUR} (not $Dort) (not (`{JEU}.Presentation` $Maitre)) (< (%d2 j (0 1800 0)) 320.0) (< (.z j) 320.0))
    (`self.Coucher`))))'''))
entrees.append(E(f'(event `Key|T` :consume false (:`Pressed` {mettre("Accelere", "(not $Accelere)")}))'))
entrees.append(E('(event `Key|M` :consume false (:`Pressed` (`self.SaisonSuivante`)))'))
entrees.append(E(f'(event `Key|Y` :consume false (:`Pressed` {mettre("HeureReelle", "(not $HeureReelle)")}))'))

print(nommer_cibles('\n\n'.join([E(g) for g in graphes] + entrees)))
