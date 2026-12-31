# La morsure mise en scène comme sur l'image : poses, caméra qui avance, lumières et titre, là où se trouve la victime.
# Un acteur par genre de victime (Maître Corvin, Chasseur, Dame, Noble). python3 BP_Morsure.py > BP_Morsure.dsl
# Les composants et les variables sont préparés par outils/unreal/morsure_creer.py et morsure_poser.py.
from commun import E, nommer_cibles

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
MOUV = '(`Character.CharacterMovement` $Joueur)'
CORPS = '(`Character.Mesh` $Joueur)'
def vec(x, y, z):
    return f'(%vec {x} {y} {z})'
def visible(comp, oui):
    return f'(`SceneComponent.SetVisibility` {oui} false :`self` {comp})'
def force(lampe, val):
    return f'(`LightComponent.SetIntensity` {val} :`self` ${lampe})'

# la caméra doit voir la victime et le Comte : le premier angle dégagé l'emporte, face au joueur de préférence
essais = [0.0, 30.0, -30.0, 60.0, -60.0, 95.0, -95.0, 135.0, -135.0, 180.0]
choix = [mettre('Lacet', 'base')]
for i, a in reversed(list(enumerate(essais))):
    point = lambda x, y, z: f'(+ o (+ (* (`KismetMathLibrary.GetForwardVector` r_{i}) {x}) (+ (* (`KismetMathLibrary.GetRightVector` r_{i}) {y}) (%vec 0.0 0.0 {z}))))'
    rayon = lambda bout, taille: (f'(`KismetSystemLibrary.SphereTraceSingle` :`Start` vise :`End` {bout} :`Radius` {taille} :`TraceChannel` "TraceTypeQuery1" '
                                  f':`bTraceComplex` false :`ActorsToIgnore` gens :`DrawDebugType` "None")')
    choix.append(f'''(bind r_{i} (%rot :`Yaw` (+ base {a})))
(bind (choc_{i} mur_{i}) {rayon(point(-12.0, 208.0, 156.0), 20.0)})
(bind (autre_{i} dos_{i}) {rayon(point(-55.0, 0.0, 130.0), 16.0)})
(if (and (not mur_{i}) (not dos_{i}))
  {mettre("Lacet", f"(+ base {a})")})''')

ev('Commencer', f'''{mettre("Joue", "true")}
{mettre("Pique", "false")}
{mettre("T", "0.0")}
{poser("Film", "false")}
{poser("Presentation", "true")}
{poser("Voile", "0.0")}
{poser("CarteNom", "$Titre")}
{poser("CarteSous", '""')}
{poser("CarteTexte", '""')}
{poser("CarteAide", '"Entrée : passer"')}
(`Actor.DisableInput` :`PlayerController` $PC :`self` $Joueur)
(`MovementComponent.StopMovementImmediately` :`self` {MOUV})
(`CharacterMovementComponent.DisableMovement` :`self` {MOUV})
(`Actor.SetActorEnableCollision` false :`self` $Joueur)
{visible(CORPS, "false")}
(%cacher $Proie true)
(bind o (%pos $Proie))
(bind base (- (.yaw (`KismetMathLibrary.FindLookAtRotation` o (%pos $Joueur))) 90.0))
(bind vise (+ o (%vec 0.0 0.0 150.0)))
(bind gens (`|MakeArray` $Joueur $Proie))
''' + '\n'.join(choix) + f'''
(`Actor.K2_SetActorLocationAndRotation` o (%rot :`Yaw` $Lacet) false true :`self` self)
(`SkinnedMeshComponent.SetSkinnedAssetAndUpdate` $MeshComte :`self` $Comte)
(`SkinnedMeshComponent.SetSkinnedAssetAndUpdate` $MeshVictime :`self` $Victime)
(`SkeletalMeshComponent.PlayAnimation` $AnimComte false :`self` $Comte)
(`SkeletalMeshComponent.PlayAnimation` $AnimVictime false :`self` $Victime)
(`SceneComponent.K2_SetRelativeLocationAndRotation` $CamDebut $CamRot false true :`self` $Vue)
(`SceneComponent.K2_SetRelativeLocation` $LieuCle false true :`self` $Cle)
(`SceneComponent.K2_SetRelativeLocation` $LieuContre false true :`self` $Contre)
(`SceneComponent.K2_SetRelativeLocation` $LieuDouce false true :`self` $Douce)
(`LightComponent.SetLightColor` $CoulCle :`self` $Cle)
(`LightComponent.SetLightColor` $CoulContre :`self` $Contre)
(`LightComponent.SetLightColor` $CoulDouce :`self` $Douce)
{force("Cle", "$ForceCle")}
{force("Contre", "$ForceContre")}
{force("Douce", "$ForceDouce")}
(`Actor.SetActorHiddenInGame` false :`self` self)
(`PlayerController.SetViewTargetWithBlend` :`self` $PC :`NewViewTarget` self :`BlendTime` 0.0)
(`GameplayStatics.SpawnSound2D` :`Sound` $Bruit)
(`self.Degager`)''')

# les voisins qui masqueraient la scène s'effacent le temps de la morsure
ev('Degager', f'''(%clear $Caches)
{mettre("Tous", '(`GameplayStatics.GetAllActorsOfClass` :`ActorClass` "/Script/Engine.SkeletalMeshActor")')}
(bind oeil (`SceneComponent.K2_GetComponentLocation` :`self` $Vue))
(for i (range 40)
  (if (< i (%len $Tous))
    (bind autre $Tous[i])
    (if (and (!= autre $Proie) (or (< (%d2 (%pos autre) oeil) 200.0) (< (%d2 (%pos autre) (%pos self)) 240.0)))
      (%cacher autre true)
      (%add $Caches autre))))''')

ev('Animer', f'''(bind a (%clamp (/ $T 7.0) 0.0 1.0))
(bind doux (* a (* a (- 3.0 (* 2.0 a)))))
(`SceneComponent.K2_SetRelativeLocation` (+ $CamDebut (* (- $CamFin $CamDebut) doux)) false true :`self` $Vue)
(if (and (>= $T 4.75) (not $Pique))
  {mettre("Pique", "true")}
  {poser("Voile", "0.4")})''')

ev('Finir', f'''(if $Joue
  {mettre("Joue", "false")}
  (`Actor.SetActorHiddenInGame` true :`self` self)
  {force("Cle", "0.0")}
  {force("Contre", "0.0")}
  {force("Douce", "0.0")}
  (%cacher $Proie false)
  (for i (range 40)
    (if (< i (%len $Caches))
      (%cacher $Caches[i] false)))
  {visible(CORPS, "true")}
  (`Actor.SetActorEnableCollision` true :`self` $Joueur)
  (`CharacterMovementComponent.SetMovementMode` "MOVE_Walking" :`self` {MOUV})
  (`Actor.EnableInput` :`PlayerController` $PC :`self` $Joueur)
  (`PlayerController.SetViewTargetWithBlend` :`self` $PC :`NewViewTarget` $Joueur :`BlendTime` 0.4)
  {poser("CarteNom", '""')}
  {poser("CarteAide", '""')}
  {poser("Presentation", "false")}
  {mettre("Attente", "20.0")}
  (if (not $DeGarde)
    {poser("Sang", f"(%min 100.0 (+ {lire('Sang')} 20.0))")}
    (`{JEU}.Dire` $Maitre "Le sang réchauffe vos veines (+20)." 2.5)))''')

ev('Passer', '''(if (and $Joue (> $T 0.6))
  (`self.Finir`))''')

ev('Appui', f'''(if (and (not $Joue) (<= $Attente 0.0))
  (if (and (not {lire("EnDefi")}) (not {lire("Presentation")}) (not {lire("Chauve")}))
    (for i (range 8)
      (if (< i (%len $Victimes))
        (bind v $Victimes[i])
        (bind j (%pos $Joueur))
        (if (and (not $Joue) (< (%d2 (%pos v) j) 170.0) (< (%abs (- (.z j) (+ (.z (%pos v)) 95.0))) 120.0))
          {mettre("Proie", "v")}
          {mettre("DeGarde", "false")}
          (`self.Commencer`))))))''')

entrees.append(E('(event `self.ReceiveBeginPlay`\n' + '\n'.join([
    mettre("Joueur", "(cast `Character` (`GameplayStatics.GetPlayerCharacter` 0))"),
    mettre("PC", "(`GameplayStatics.GetPlayerController` 0)"),
    mettre("Maitre", f'(cast `{JEU}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{JEU}.BP_Jeu_C"))'),
    mettre("Joue", "false"), mettre("Attente", "0.0"),
    force("Cle", "0.0"), force("Contre", "0.0"), force("Douce", "0.0"),
    '(`Actor.SetActorHiddenInGame` true :`self` self)']) + ')'))
# pour les gardes, c'est le jeu qui annonce la morsure (BP_Jeu.Mordu)
entrees.append(E(f'''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Joueur) (`KismetSystemLibrary.IsValid` $Maitre))
    {mettre("Attente", "(- $Attente DeltaSeconds)")}
    (if $Joue
      {mettre("T", "(+ $T DeltaSeconds)")}
      (`self.Animer`)
      (if (> $T 7.0)
        (`self.Finir`))
      (else
        (if $AvecGardes
          (if (`KismetSystemLibrary.IsValid` {lire("Mordu")})
            {mettre("Proie", lire("Mordu"))}
            {poser("Mordu", "$Rien")}
            {mettre("DeGarde", "true")}
            (`self.Commencer`)))))))'''))
entrees.append('(event `Key|E` :consume false (:`Pressed` (`self.Appui`)))')
for touche in ('Enter', 'LeftMouseButton'):
    entrees.append(f'(event `Key|{touche}` :consume false (:`Pressed` (`self.Passer`)))')

print(nommer_cibles('\n\n'.join([E(g) for g in graphes] + entrees)))
