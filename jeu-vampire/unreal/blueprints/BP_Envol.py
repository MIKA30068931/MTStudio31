# La transformation en chauve-souris, jouée dans le jeu là où le Comte se trouve : ses mains se joignent, les volutes
# rouges et noires s'enroulent, la fumée l'avale et les chauves-souris s'envolent. python3 BP_Envol.py > BP_Envol.dsl
# Les composants, les matières et le geste sont préparés par outils/unreal/envol_creer.py.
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

def fois(*l):
    return l[0] if len(l) == 1 else f'(* {l[0]} {fois(*l[1:])})'
def plus(*l):
    return l[0] if len(l) == 1 else f'(+ {l[0]} {plus(*l[1:])})'
def rampe(debut, duree):
    return f'(%clamp (/ (- $T {debut}) {duree}) 0.0 1.0)'
def vec(x, y, z):
    return f'(%vec {x} {y} {z})'
def visible(comp, oui, enfants='false'):
    return f'(`SceneComponent.SetVisibility` {oui} {enfants} :`self` {comp})'
def instance(comp, i, lieu, rotation, taille):
    return (f'(`InstancedStaticMeshComponent.UpdateInstanceTransform` {i} (`KismetMathLibrary.MakeTransform` {lieu} {rotation} {taille}) '
            f'false true true :`self` ${comp})')

VOLUTES = [(210.0, 0.0, 1.0), (-170.0, 70.0, 1.12), (260.0, 150.0, 0.9), (-240.0, 230.0, 1.05), (300.0, 300.0, 0.8)]
FUMEES, BETES = 40, 6

# la caméra se place devant le Comte ; si un mur gêne, de côté ou derrière : le premier angle libre l'emporte
essais = [20.0, -20.0, 65.0, -65.0, 120.0, -120.0]
choix = [mettre('Lacet', '(+ face 20.0)')]
for a in reversed(essais):
    bout = f'(+ poitrine (* (`KismetMathLibrary.GetForwardVector` (%rot :`Yaw` (+ face {a}))) 340.0))'
    choix.append(f'''(bind (choc_{int(a + 200)} bloque_{int(a + 200)}) (`KismetSystemLibrary.SphereTraceSingle` :`Start` poitrine :`End` {bout} :`Radius` 38.0 :`TraceChannel` "TraceTypeQuery1" :`bTraceComplex` false :`DrawDebugType` "None"))
(if (not bloque_{int(a + 200)})
  {mettre("Lacet", f"(+ face {a})")})''')

ev('Commencer', f'''{mettre("Joue", "true")}
{mettre("Parti", "false")}
{mettre("T", "0.0")}
{poser("Film", "false")}
{poser("Presentation", "true")}
{poser("Voile", "0.0")}
{poser("CarteNom", '""')}
{poser("CarteSous", '""')}
{poser("CarteTexte", '""')}
{poser("CarteAide", '"Entrée : passer"')}
(`Actor.DisableInput` :`PlayerController` $PC :`self` $Joueur)
(`MovementComponent.StopMovementImmediately` :`self` {MOUV})
(`CharacterMovementComponent.DisableMovement` :`self` {MOUV})
(`Actor.SetActorEnableCollision` false :`self` $Joueur)
(bind p (%pos $Joueur))
(bind face (.yaw (`Actor.K2_GetActorRotation` $Joueur)))
(bind poitrine (+ p (%vec 0.0 0.0 25.0)))
''' + '\n'.join(choix) + f'''
(`Actor.K2_SetActorLocation` (- p (%vec 0.0 0.0 96.0)) false true :`self` self)
(`Actor.K2_SetActorRotation` (%rot :`Yaw` face) true :`self` self)
(`SceneComponent.K2_SetWorldRotation` (%rot :`Yaw` (+ $Lacet 180.0)) false true :`self` $Bras)
(`Actor.SetActorHiddenInGame` false :`self` self)
(`PlayerController.SetViewTargetWithBlend` :`self` $PC :`NewViewTarget` self :`BlendTime` 0.35)
(`SkeletalMeshComponent.PlayAnimation` $Geste false :`self` {CORPS})
(`GameplayStatics.SpawnSound2D` :`Sound` $Bruit)
(`self.Animer`)''')

# tout ce qui tourne autour de lui, image par image ($T secondes écoulées) ; repère de l'acteur : +X devant le Comte
corps = [f'''(bind force (* {rampe(0.6, 0.8)} (- 1.0 {rampe(2.7, 0.6)})))
(bind serre (- 1.2 (* 0.5 {rampe(0.8, 1.8)})))''']
for i, (vitesse, phase, taille) in enumerate(VOLUTES):
    r = f'(* serre {taille})'
    corps.append(f'''(`SceneComponent.K2_SetRelativeRotation` (%rot :`Yaw` (+ {phase} (* $T {vitesse}))) false true :`self` $Ruban{i})
(`SceneComponent.SetRelativeScale3D` {vec(r, r, plus("0.75", fois("0.25", "force")))} :`self` $Ruban{i})
(`MaterialInstanceDynamic.SetScalarParameterValue` "Force" force :`self` $Mat{i})''')
corps.append(f'''(`LightComponent.SetIntensity` (* force 7.0) :`self` $Lueur)
(bind noir (* {rampe(1.3, 0.9)} (- 1.0 {rampe(3.0, 1.1)})))
(bind eclate {rampe(2.75, 1.4)})
(`MaterialInstanceDynamic.SetScalarParameterValue` "Force" (* noir 0.9) :`self` $MatF)
(for j (range {FUMEES})
  (bind n (`KismetMathLibrary.Conv_IntToDouble` j))
  (bind angle (+ (* n 137.5) (* $T (+ 150.0 (* 70.0 (`KismetMathLibrary.Percent_FloatFloat` (* n 0.237) 1.0))))))
  (bind h (`KismetMathLibrary.Percent_FloatFloat` (+ (* n 0.618) (* $T 0.3)) 1.0))
  (bind rayon (+ (+ 14.0 (* 34.0 (`KismetMathLibrary.Percent_FloatFloat` (* n 0.373) 1.0))) (* eclate 110.0)))
  (bind gros (* (+ 0.36 (* 0.42 (`KismetMathLibrary.Percent_FloatFloat` (* n 0.731) 1.0))) (+ 0.4 (* 0.85 noir))))
  {instance("Fumee", "j", vec("(* rayon (%cos angle))", "(* rayon (%sin angle))", "(+ 15.0 (* h 185.0))"), "(%rot :`Yaw` angle)", vec("gros", "gros", "(* gros 0.8)"))})
(if (and (>= $T 2.75) (not $Parti))
  {mettre("Parti", "true")}
  {visible(CORPS, "false")})
(bind envol {rampe(2.7, 1.75)})
(bind sorties (>= $T 2.7))''')
for k in range(BETES):
    if k == 0:  # la grande : elle monte vers la caméra puis file au-dessus
        x, y, z = '(* 130.0 envol)', '(+ (* -90.0 envol) (* 55.0 (%sin (* envol 260.0))))', '(+ 115.0 (* 235.0 (* envol envol)))'
        cap, gros = '(- 0.0 (* 45.0 envol))', 0.85
    else:
        a = 60.0 * k + 20.0
        ray = f'(+ 20.0 (* {230.0 + 25 * k} envol))'
        x, y = f'(* {ray} (%cos {a}))', f'(* {ray} (%sin {a}))'
        z = f'(+ {85.0 + 18 * k} (+ (* {150.0 + 30 * k} envol) (* 28.0 (%sin (+ (* $T {310.0 + 40 * k}) {a})))))'
        cap, gros = str(a), 0.22 + 0.04 * k
    battement = f'(* 45.0 (%sin (+ (* $T {1000.0 + 55 * k}) {k * 70.0})))'
    taille = f'(select `bool` sorties :`false` 0.0 :`true` (* $Taille {gros}))'
    lieu = vec(x, y, z)
    orient = f'(%rot :`Yaw` (+ {cap} 90.0))'
    corps.append(f'''(bind lieu_{k} {lieu})
(bind b_{k} {battement})
(bind t_{k} {taille})
(bind taille_{k} {vec(f"t_{k}", f"t_{k}", f"t_{k}")})
{instance("Corps", k, f"lieu_{k}", orient, f"taille_{k}")}
{instance("AileG", k, f"lieu_{k}", f"(`KismetMathLibrary.ComposeRotators` (%rot :`Pitch` b_{k}) {orient})", f"taille_{k}")}
{instance("AileD", k, f"lieu_{k}", f"(`KismetMathLibrary.ComposeRotators` (%rot :`Pitch` (- 0.0 b_{k})) {orient})", f"taille_{k}")}''')
# la caméra lève les yeux pour suivre l'envol
corps.append('(`SceneComponent.K2_SetWorldRotation` (%rot :`Pitch` (* 16.0 (* envol envol)) :`Yaw` (+ $Lacet 180.0)) false true :`self` $Bras)')
ev('Animer', '\n'.join(corps))

ev('Finir', f'''(if $Joue
  {mettre("Joue", "false")}
  {visible(CORPS, "true")}
  (`SkeletalMeshComponent.SetAnimationMode` "AnimationBlueprint" :`self` {CORPS})
  (`Actor.SetActorHiddenInGame` true :`self` self)
  (`Actor.SetActorEnableCollision` true :`self` $Joueur)
  (`CharacterMovementComponent.SetMovementMode` "MOVE_Walking" :`self` {MOUV})
  (`Actor.EnableInput` :`PlayerController` $PC :`self` $Joueur)
  (`PlayerController.SetViewTargetWithBlend` :`self` $PC :`NewViewTarget` $Joueur :`BlendTime` 0.4)
  {poser("CarteAide", '""')}
  {poser("Presentation", "false")}
  (`{JEU}.Transformer` $Maitre))''')

ev('Passer', '''(if (and $Joue (> $T 0.5))
  (`self.Finir`))''')

debut = [mettre("Joueur", "(cast `Character` (`GameplayStatics.GetPlayerCharacter` 0))"),
         mettre("PC", "(`GameplayStatics.GetPlayerController` 0)"),
         mettre("Maitre", f'(cast `{JEU}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{JEU}.BP_Jeu_C"))'),
         mettre("Joue", "false"),
         '(`Actor.SetActorHiddenInGame` true :`self` self)']
for i in range(len(VOLUTES)):
    debut.append(mettre(f'Mat{i}', f'(`PrimitiveComponent.CreateDynamicMaterialInstance` :`ElementIndex` 0 :`self` $Ruban{i})'))
debut.append(mettre('MatF', '(`PrimitiveComponent.CreateDynamicMaterialInstance` :`ElementIndex` 0 :`self` $Fumee)'))
zero = '(`KismetMathLibrary.MakeTransform` (%vec 0.0 0.0 0.0) (%rot :`Yaw` 0.0) (0.0 0.0 0.0))'
debut.append(f'''(for i (range {FUMEES})
  (`InstancedStaticMeshComponent.AddInstance` {zero} false :`self` $Fumee))
(for k (range {BETES})
  (`InstancedStaticMeshComponent.AddInstance` {zero} false :`self` $Corps)
  (`InstancedStaticMeshComponent.AddInstance` {zero} false :`self` $AileG)
  (`InstancedStaticMeshComponent.AddInstance` {zero} false :`self` $AileD))''')
entrees.append(E('(event `self.ReceiveBeginPlay`\n' + '\n'.join(debut) + ')'))
entrees.append(E(f'''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Joueur) (`KismetSystemLibrary.IsValid` $Maitre))
    (if $Joue
      {mettre("T", "(+ $T DeltaSeconds)")}
      (`self.Animer`)
      (if (> $T 4.5)
        (`self.Finir`))
      (else
        (if {lire("DemandeChauve")}
          {poser("DemandeChauve", "false")}
          (if (not {lire("Presentation")})
            (`self.Commencer`)))))))'''))
for touche in ('Enter', 'LeftMouseButton'):
    entrees.append(f'(event `Key|{touche}` :consume false (:`Pressed` (`self.Passer`)))')

print(nommer_cibles('\n\n'.join([E(g) for g in graphes] + entrees)))
