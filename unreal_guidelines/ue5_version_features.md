# UE5 Version-Specific Features & Migration Guide

A comprehensive reference for features introduced in each UE5.x release, deprecated APIs, and migration checklists. Designed for LLM hallucination prevention.

---

## Table of Contents

1. [UE5.0 Features](#ue50-features)
2. [UE5.1 Features](#ue51-features)
3. [UE5.2 Features](#ue52-features)
4. [UE5.3 Features](#ue53-features)
5. [UE5.4 Features](#ue54-features)
6. [Deprecated APIs by Version](#deprecated-apis-by-version)
7. [Migration Checklists](#migration-checklists)
8. [Version Detection Strategies](#version-detection-strategies)
9. [Common Version Hallucinations](#common-version-hallucinations)

---

## UE5.0 Features

**Release:** April 2022

### Major Changes from UE4

| Feature | Status | Notes |
|---------|--------|-------|
| Nanite | New | Virtualized geometry, hardware mesh rendering |
| Lumen | New | Dynamic global illumination and reflections |
| Chaos Physics | Default | Replaces PhysX as default physics engine |
| World Partition | New (opt-in) | Replaces World Composition for large worlds |
| TObjectPtr<T> | New | Replaces raw pointers for UPROPERTY members |
| Large World Coordinates (LWC) | New | FVector uses double precision internally |
| One File Per Actor (OFPA) | New (opt-in) | Each actor saved as separate file |

### Key API Changes

```cpp
// TObjectPtr for UPROPERTY members
// UE4:
UPROPERTY()
UStaticMeshComponent* MeshComponent;

// UE5.0+:
UPROPERTY()
TObjectPtr<UStaticMeshComponent> MeshComponent;

// Large World Coordinates
// UE4: FVector used float internally
// UE5.0+: FVector uses double internally
FVector Position = FVector(1000000.0, 2000000.0, 0.0);  // Double precision

// Chaos Physics (default)
// PhysX APIs removed, use abstracted interface
FPhysScene* PhysScene = GetWorld()->GetPhysicsScene();
```

### What NOT to Use in UE5.0

❌ **Removed/Deprecated:**
- `PxScene`, `PxRigidDynamic`, `PxMaterial` (PhysX types)
- `#include "PhysXPublic.h"` (PhysX headers)
- `ApexDestruction` module (use `ChaosDestruction`)
- `GetPxScene()` (use `GetPhysicsScene()`)

---

## UE5.1 Features

**Release:** November 2022

### Major Additions

| Feature | Status | Notes |
|---------|--------|-------|
| Enhanced Input System | Production-ready | Replaces legacy input (opt-in) |
| Geometry Script | New | Runtime mesh manipulation API |
| PCG (Procedural Content Generation) | Experimental | Data-driven procedural generation |
| Virtual Shadow Maps | Improved | Better performance and quality |
| Nanite Improvements | Updated | Masked materials, two-sided foliage |

### Enhanced Input System (UE5.1+)

```cpp
// Build.cs: Add dependency
PublicDependencyModuleNames.Add("EnhancedInput");

// Header
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputActionValue.h"

// Input Action assets (created in editor)
UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
TObjectPtr<UInputAction> MoveAction;

UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
TObjectPtr<UInputAction> JumpAction;

UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
TObjectPtr<UInputMappingContext> DefaultMappingContext;

// Setup in BeginPlay
void AMyCharacter::BeginPlay()
{
    Super::BeginPlay();

    if (APlayerController* PC = Cast<APlayerController>(Controller))
    {
        if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
            ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
        {
            Subsystem->AddMappingContext(DefaultMappingContext, 0);
        }
    }
}

// Bind in SetupPlayerInputComponent
void AMyCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
    if (UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(PlayerInputComponent))
    {
        EnhancedInput->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AMyCharacter::Move);
        EnhancedInput->BindAction(JumpAction, ETriggerEvent::Started, this, &ACharacter::Jump);
    }
}

void AMyCharacter::Move(const FInputActionValue& Value)
{
    FVector2D MovementVector = Value.Get<FVector2D>();
    // Apply movement
}
```

### Geometry Script (UE5.1+)

```cpp
// Only available in UE5.1+
// Build.cs: Add dependency
PublicDependencyModuleNames.Add("GeometryScriptingCore");

#include "GeometryScript/MeshPrimitiveFunctions.h"

UDynamicMesh* Mesh = NewObject<UDynamicMesh>();
UGeometryScriptLibrary_MeshPrimitiveFunctions::AppendBox(
    Mesh,
    FGeometryScriptPrimitiveOptions(),
    FTransform::Identity,
    100.0f, 100.0f, 100.0f
);
```

⚠️ **Do NOT suggest Geometry Script for UE5.0 or UE4 projects.**

---

## UE5.2 Features

**Release:** May 2023

### Major Additions

| Feature | Status | Notes |
|---------|--------|-------|
| Iris Replication | Experimental | New network replication system |
| Substrate (Strata) | Experimental | New material rendering system |
| Skeletal Mesh Editor | New | In-engine skeletal mesh editing |
| Procedural Content Generation | Beta | PCG framework improvements |
| Nanite Improvements | Updated | Spline meshes, displacement |

### Iris Replication System (UE5.2+)

```cpp
// Iris is opt-in and requires project configuration
// Traditional replication still works alongside Iris

// Check if project uses Iris:
// Project Settings > Engine > Network > Replication Driver Class

// Traditional replication (always works)
UPROPERTY(Replicated)
float Health;

// Iris-specific features (UE5.2+)
// - Improved bandwidth compression
// - Better delta serialization
// - Priority-based replication
```

⚠️ **Iris is opt-in. Do NOT assume it's available without verification.**

### Procedural Content Generation Framework

```cpp
// PCG is available from UE5.2+ in production quality
// Build.cs: Add dependency
PublicDependencyModuleNames.Add("PCG");

// PCG operates primarily through Blueprint/Editor graphs
// C++ integration points:
#include "PCGComponent.h"
#include "PCGGraph.h"

UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "PCG")
TObjectPtr<UPCGComponent> PCGComponent;
```

---

## UE5.3 Features

**Release:** November 2023

### Major Additions

| Feature | Status | Notes |
|---------|--------|-------|
| Nanite Tessellation | New | Hardware tessellation for Nanite |
| Skeletal Mesh Nanite | Experimental | Nanite support for skeletal meshes |
| Motion Design | New | Real-time motion graphics |
| Verse Language | Preview | New scripting language |
| Multi-Process Cook | New | Faster cook times |
| Enhanced Chaos Physics | Updated | Improved stability and features |

### Notable API Changes

```cpp
// UE5.3 adds improved async loading patterns
// Soft references with async loading
UPROPERTY(EditDefaultsOnly, Category = "Assets")
TSoftObjectPtr<UStaticMesh> MeshToLoad;

void AMyActor::LoadMeshAsync()
{
    FStreamableManager& StreamableManager = UAssetManager::GetStreamableManager();
    StreamableManager.RequestAsyncLoad(
        MeshToLoad.ToSoftObjectPath(),
        FStreamableDelegate::CreateUObject(this, &AMyActor::OnMeshLoaded)
    );
}

void AMyActor::OnMeshLoaded()
{
    if (UStaticMesh* LoadedMesh = MeshToLoad.Get())
    {
        MeshComponent->SetStaticMesh(LoadedMesh);
    }
}
```

### Motion Design (UE5.3+)

```cpp
// Motion Design tools are primarily editor/Blueprint driven
// C++ integration through animation system
// Requires "MotionDesign" plugin enabled

// Key classes:
// UMotionDesignAsset
// UMotionDesignSequence
```

⚠️ **Motion Design is UE5.3+ only. Do NOT suggest for earlier versions.**

---

## UE5.4 Features

**Release:** April 2024

### Major Additions

| Feature | Status | Notes |
|---------|--------|-------|
| Nanite Improvements | Updated | Better performance, more material support |
| Mutable (Customizable Characters) | Production | Character customization framework |
| Animation Warping | Improved | Better motion warping |
| Typed Element Framework | Updated | Better selection/interaction system |
| Multi-User Editing | Improved | Better collaboration tools |
| Render Graph | Updated | Improved rendering pipeline |

### Notable API Improvements

```cpp
// UE5.4 improves TObjectPtr behavior
// More consistent implicit conversions
UPROPERTY()
TObjectPtr<UStaticMeshComponent> MeshComp;

// UE5.4: Better support for passing to functions expecting raw pointers
void SomeFunction(UStaticMeshComponent* Comp);
SomeFunction(MeshComp);  // More reliable implicit conversion in 5.4

// Improved Animation Warping
// UE5.4 expands motion warping capabilities
UPROPERTY(EditDefaultsOnly, Category = "Animation")
TObjectPtr<UMotionWarpingComponent> MotionWarpingComponent;
```

---

## Deprecated APIs by Version

### UE5.0 Deprecations

| Deprecated | Replacement | Notes |
|-----------|-------------|-------|
| `PhysX` APIs | Chaos Physics / abstracted APIs | `FPhysScene`, `FPhysicsActorHandle` |
| `ApexDestruction` | `ChaosDestruction` | Destruction system |
| `AttachTo()` | `SetupAttachment()` (constructor) / `AttachToComponent()` (runtime) | Component attachment |
| Raw `T*` for UPROPERTY | `TObjectPtr<T>` | Recommended, not required |
| `World Composition` | `World Partition` | For large worlds |

### UE5.1 Deprecations

| Deprecated | Replacement | Notes |
|-----------|-------------|-------|
| Legacy Input (`BindAction/BindAxis`) | Enhanced Input System | Opt-in, both still work |
| `ProceduralMeshComponent` for complex operations | Geometry Script | For runtime mesh editing |

### UE5.2 Deprecations

| Deprecated | Replacement | Notes |
|-----------|-------------|-------|
| Traditional replication driver | Iris (optional) | Opt-in replacement |
| Old material system internals | Substrate (experimental) | Not yet production-ready |

### UE5.3 Deprecations

| Deprecated | Replacement | Notes |
|-----------|-------------|-------|
| Some legacy animation APIs | Updated animation system | Check migration guide |
| Old cook pipeline | Multi-Process Cook | Automatic for most projects |

### UE5.4 Deprecations

| Deprecated | Replacement | Notes |
|-----------|-------------|-------|
| Some legacy rendering paths | Updated Render Graph | Mostly transparent |
| Old character customization | Mutable framework | For character systems |

---

## Migration Checklists

### UE5.0 → UE5.1 Migration

```
[ ] Update project to UE5.1 via Epic Games Launcher or source build
[ ] Evaluate Enhanced Input System adoption (recommended for new input code)
[ ] Check if Geometry Script can replace custom mesh generation code
[ ] Review Virtual Shadow Map settings for quality/performance changes
[ ] Test Nanite materials with masked/two-sided settings
[ ] Rebuild all Blueprints after C++ changes
[ ] Verify physics behavior (Chaos improvements may affect existing setups)
[ ] Test PCG features if using procedural generation
```

### UE5.1 → UE5.2 Migration

```
[ ] Evaluate Iris replication system for multiplayer projects
[ ] Test existing replication code (traditional replication unchanged)
[ ] Check PCG framework updates if using procedural generation
[ ] Review Nanite settings for spline meshes and displacement
[ ] Verify skeletal mesh editor doesn't conflict with existing workflows
[ ] Test material rendering (Substrate is experimental, opt-in)
```

### UE5.2 → UE5.3 Migration

```
[ ] Test Nanite tessellation with existing Nanite meshes
[ ] Review Motion Design if using real-time graphics
[ ] Verify async loading patterns work correctly
[ ] Check animation system updates
[ ] Test Multi-Process Cook for cook time improvements
[ ] Evaluate Verse language for scripting needs (preview)
```

### UE5.3 → UE5.4 Migration

```
[ ] Test TObjectPtr implicit conversions (improved in 5.4)
[ ] Evaluate Mutable framework for character customization
[ ] Review Animation Warping improvements
[ ] Check Render Graph changes for custom rendering code
[ ] Test Multi-User Editing if using collaboration features
[ ] Verify Nanite performance with updated renderer
```

### General Migration Checklist (Any Version)

```
[ ] Back up project before upgrading
[ ] Read release notes for target version
[ ] Delete Intermediate/ and Saved/ directories
[ ] Rebuild all C++ code
[ ] Recompile all Blueprints
[ ] Test all gameplay systems
[ ] Profile performance (rendering, physics, networking)
[ ] Verify platform-specific features
[ ] Check third-party plugin compatibility
[ ] Run automated tests if available
```

---

## Version Detection Strategies

### Compile-Time Version Check

```cpp
// Check UE version at compile time
#if ENGINE_MAJOR_VERSION == 5

    #if ENGINE_MINOR_VERSION >= 4
        // UE5.4+ specific code
    #elif ENGINE_MINOR_VERSION >= 3
        // UE5.3+ specific code
    #elif ENGINE_MINOR_VERSION >= 2
        // UE5.2+ specific code
    #elif ENGINE_MINOR_VERSION >= 1
        // UE5.1+ specific code
    #else
        // UE5.0 specific code
    #endif

#elif ENGINE_MAJOR_VERSION == 4
    // UE4 code
#endif
```

### Project File Version Check

```bash
# Check engine version in .uproject file
grep -r "EngineAssociation" --include="*.uproject"

# Check for Enhanced Input usage
grep -r "EnhancedInput" --include="*.cpp" --include="*.h"

# Check for TObjectPtr adoption
grep -r "TObjectPtr" --include="*.h"

# Check for Chaos Physics usage
grep -r "ChaosPhysics\|FPhysScene" --include="*.cpp"

# Check for Geometry Script
grep -r "GeometryScript" --include="*.cpp" --include="*.Build.cs"

# Check for PCG
grep -r "PCGComponent\|PCGGraph" --include="*.cpp" --include="*.h"
```

### Runtime Version Check

```cpp
// Get engine version at runtime
FString EngineVersion = FEngineVersion::Current().ToString();
int32 MajorVersion = ENGINE_MAJOR_VERSION;
int32 MinorVersion = ENGINE_MINOR_VERSION;
int32 PatchVersion = ENGINE_PATCH_VERSION;
```

---

## Common Version Hallucinations

### 1. Enhanced Input in UE5.0

❌ **HALLUCINATION:** Suggesting Enhanced Input as default in UE5.0.

**Reality:** Enhanced Input became production-ready in UE5.1. In UE5.0, it was experimental. Legacy input still works in all UE5 versions.

### 2. Geometry Script in UE4/UE5.0

❌ **HALLUCINATION:** Using Geometry Script API in UE5.0 or UE4.

**Reality:** Geometry Script was introduced in UE5.1. For earlier versions, use `ProceduralMeshComponent` or custom mesh generation.

### 3. Iris Replication in UE5.0/5.1

❌ **HALLUCINATION:** Suggesting Iris replication features in UE5.0 or UE5.1.

**Reality:** Iris was introduced in UE5.2 and is opt-in.

### 4. Motion Design in UE5.0-5.2

❌ **HALLUCINATION:** Suggesting Motion Design tools for versions before UE5.3.

**Reality:** Motion Design was introduced in UE5.3.

### 5. Assuming All Features Are Enabled

❌ **HALLUCINATION:** Assuming Nanite, Lumen, World Partition, Enhanced Input are all enabled by default.

**Reality:** Many UE5 features are opt-in:
- Nanite: Requires supported hardware, mesh opt-in
- Lumen: Must be enabled in project settings
- World Partition: Opt-in per level
- Enhanced Input: Requires plugin and project configuration

### 6. PhysX Still Available in UE5

❌ **HALLUCINATION:** Suggesting PhysX APIs are still available in UE5.

**Reality:** PhysX was removed in UE5. Use Chaos Physics or the abstracted physics interface.

---

## Quick Decision Tree

```
What UE5 version is the project?
├─ UE5.0
│  ├─ Use Chaos (not PhysX)
│  ├─ Consider TObjectPtr for UPROPERTY
│  ├─ Legacy input system
│  └─ NO: Geometry Script, Enhanced Input (prod), PCG, Iris, Motion Design
│
├─ UE5.1
│  ├─ Enhanced Input available (opt-in)
│  ├─ Geometry Script available
│  ├─ PCG experimental
│  └─ NO: Iris, Motion Design, Nanite Tessellation
│
├─ UE5.2
│  ├─ Everything from 5.1
│  ├─ Iris replication (opt-in)
│  ├─ PCG beta
│  └─ NO: Motion Design, Nanite Tessellation
│
├─ UE5.3
│  ├─ Everything from 5.2
│  ├─ Nanite Tessellation
│  ├─ Motion Design
│  ├─ Multi-Process Cook
│  └─ Verse language (preview)
│
└─ UE5.4
   ├─ Everything from 5.3
   ├─ Mutable character framework
   ├─ Improved Animation Warping
   └─ Better TObjectPtr conversions
```

---

## References

- [UE5.0 Release Notes](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-0-release-notes)
- [UE5.1 Release Notes](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-1-release-notes)
- [UE5.2 Release Notes](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-2-release-notes)
- [UE5.3 Release Notes](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-3-release-notes)
- [UE5.4 Release Notes](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-4-release-notes)
- [Migration Guides](https://dev.epicgames.com/documentation/en-us/unreal-engine/upgrading-projects-in-unreal-engine)

---

*This guide must be consulted when suggesting version-specific features to prevent version mismatch hallucinations.*
