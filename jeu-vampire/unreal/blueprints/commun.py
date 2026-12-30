# Outils communs pour fabriquer le texte des graphes Blueprint.
import re

def q(n):
    return '`' + n + '`'

def E(s):
    # raccourcis : $X = variable du Blueprint ; @T[i] = élément de tableau ; {pos a} = position d'un acteur
    while True:
        m = re.search(r'\$(\w+)\[', s)
        if not m:
            break
        prof, j = 1, m.end()
        while prof:
            prof += {'[': 1, ']': -1}.get(s[j], 0)
            j += 1
        s = s[:m.start()] + f'(`|GetArrayItem` (`self.{m.group(1)}`) {E(s[m.end():j - 1])})' + s[j:]
    s = re.sub(r'\$(\w+)', r'(`self.\1`)', s)
    for court, long in (('%set', '`KismetArrayLibrary.Array_Set`'), ('%add', '`KismetArrayLibrary.Array_Add`'), ('%len', '`KismetArrayLibrary.Array_Length`'),
                        ('%clear', '`KismetArrayLibrary.Array_Clear`'), ('%pos', '`Actor.K2_GetActorLocation`'), ('%goto', '`Actor.K2_SetActorLocation`'),
                        ('%tourner', '`Actor.K2_SetActorRotation`'), ('%cacher', '`Actor.SetActorHiddenInGame`'), ('%d2', '`KismetMathLibrary.Vector_Distance2D`'),
                        ('%vec', '`KismetMathLibrary.MakeVector`'), ('%rot', '`KismetMathLibrary.MakeRotator`'), ('%sin', '`KismetMathLibrary.DegSin`'),
                        ('%cos', '`KismetMathLibrary.DegCos`'), ('%atan2', '`KismetMathLibrary.DegAtan2`'), ('%norm', '`KismetMathLibrary.NormalizeAxis`'),
                        ('%abs', '`KismetMathLibrary.Abs`'), ('%min', '`KismetMathLibrary.FMin`'), ('%max', '`KismetMathLibrary.FMax`'), ('%clamp', '`KismetMathLibrary.FClamp`'),
                        ('%hasardi', '`KismetMathLibrary.RandomIntegerInRange`'), ('%hasard', '`KismetMathLibrary.RandomFloatInRange`'),
                        ('%cat', '`KismetStringLibrary.Concat_StrStr`'), ('%str', '`KismetStringLibrary.Conv_IntToString`'), ('%arrondi', '`KismetMathLibrary.Round`')):
        s = s.replace(court, long)
    return s

def cat(*l):
    return l[0] if len(l) == 1 else f'(%cat {l[0]} {cat(*l[1:])})'

# Sur les fonctions d'un autre objet, la cible doit être nommée (:`self`) : on la déplace en fin d'appel.
METHODES = ['Actor.K2_AddActorWorldOffset', 'Actor.K2_AddActorWorldRotation', 'Actor.K2_GetActorLocation', 'Actor.K2_SetActorLocation',
            'Actor.K2_SetActorRotation', 'Actor.K2_GetActorRotation', 'Actor.K2_SetActorLocationAndRotation', 'Actor.SetActorHiddenInGame',
            'Actor.SetActorScale3D', 'SceneComponent.SetVisibility', 'SceneComponent.K2_SetWorldLocationAndRotation', 'SceneComponent.K2_SetRelativeRotation',
            'SkeletalMeshComponent.PlayAnimation', 'LightComponent.SetLightColor', 'SkyLightComponent.SetIntensity', 'ExponentialHeightFogComponent.SetFogDensity',
            'SceneComponent.K2_SetWorldLocation', 'SceneComponent.K2_SetRelativeLocationAndRotation', 'Controller.SetControlRotation', 'PlayerCameraManager.StartCameraFade',
            'InstancedStaticMeshComponent.AddInstance', 'Actor.GetComponentByClass', '/Game/Glencairn/Jeu/BP_Jeu.Dire', '/Game/Glencairn/Jeu/BP_Jeu.Transformer', 'LightComponent.SetIntensity', 'PrimitiveComponent.SetMaterial', 'Pawn.AddMovementInput', 'Actor.DisableInput', 'Actor.EnableInput', 'PlayerController.SetViewTargetWithBlend',
            'MovementComponent.StopMovementImmediately', 'Controller.GetControlRotation',
            'SkeletalMeshComponent.SetAnimationMode', 'CharacterMovementComponent.DisableMovement', 'CharacterMovementComponent.SetMovementMode',
            'Actor.SetActorEnableCollision', 'AudioComponent.FadeOut']

def bout(s, i):
    # fin de l'expression qui commence en i
    prof = 0
    j = i
    while j < len(s):
        c = s[j]
        if c == '"':
            j = s.index('"', j + 1)
        elif c == '`':
            j = s.index('`', j + 1)
        elif c == '(':
            prof += 1
        elif c == ')':
            if prof == 0:
                return j
            prof -= 1
            if prof == 0:
                return j + 1
        elif c.isspace() and prof == 0:
            return j
        j += 1
    return j

def deja_nommee(appel):
    # vrai si :`self` figure déjà parmi les arguments de cet appel (et non d'un appel imbriqué)
    i = appel.index('` ') + 2
    while i < len(appel) - 1:
        if appel[i].isspace():
            i += 1
            continue
        if appel.startswith(':`self`', i):
            return True
        i = max(bout(appel, i), i + 1)
    return False

def nommer_cibles(s):
    debuts = sorted((m.start() for n in METHODES for m in re.finditer(re.escape('(`%s` ' % n), s)), reverse=True)
    for d in debuts:
        i = s.index('` ', d) + 2
        if deja_nommee(s[d:bout(s, d)]):
            continue
        f = bout(s, i)
        cible = s[i:f]
        fin = bout(s, d) - 1
        reste = s[f:fin].strip()
        s = s[:i] + (reste + ' ' if reste else '') + ':`self` ' + cible + s[fin:]
    return s

