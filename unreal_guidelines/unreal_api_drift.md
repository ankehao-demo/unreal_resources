# Unreal API Drift: UE4 vs UE5 Migration Guide

## Critical Rule: Assume UE5 Unless Told Otherwise

**When working with Unreal C++, default to UE5 APIs and patterns. If the user is on UE4, they will tell you.**

---

## 1. Pointer Types: TObjectPtr vs Raw Pointers

### The Drift

**UE4 Pattern (Pre-2022):**
```cpp
UPROPERTY()
UStaticMeshComponent* MeshComponent;

UPROPERTY()
AActor* TargetActor;
```

**UE5 Pattern (2022+):**
```cpp
UPROPERTY()
TObjectPtr<UStaticMeshComponent> MeshComponent;

UPROPERTY()
TObjectPtr<AActor> TargetActor;
```

### Why This Matters

- **Performance**: `TObjectPtr` enables lazy loading in the editor, reducing memory overhead
- **Safety**: Better null-checking and validation
- **Future-proofing**: Epic is moving toward `TObjectPtr` as the standard

### When to Use Each

| Context | Use | Reason |
|---------|-----|--------|
| UPROPERTY member variables | `TObjectPtr<T>` | Editor optimization, Epic's direction |
| Local variables | `T*` | No serialization, raw pointer is fine |
| Function parameters | `T*` | Interop with existing APIs |
| Return values | `T*` | Standard convention |
| Non-UObject pointers | `T*` | `TObjectPtr` only works with UObject-derived types |

### ⚠️ Verification Strategy

**Before generating code:**
1. Check if the project uses `TObjectPtr` in existing files
2. Search: `grep -r "TObjectPtr" --include="*.h"` to see project patterns
3. **When uncertain, ask**: "Are you using UE5? Should I use `TObjectPtr` for member variables?"

### Migration Pattern

```cpp
// UE4 → UE5 Migration
// OLD
UPROPERTY(EditAnywhere)
UStaticMeshComponent* Mesh;

// NEW
UPROPERTY(EditAnywhere)
TObjectPtr<UStaticMeshComponent> Mesh;

// Usage remains the same (implicit conversion)
if (Mesh)
{
    Mesh->SetVisibility(false);
}
```

---

## 2. Physics API: PhysX → Chaos

### The Drift

**UE4 used PhysX** (NVIDIA's physics engine)
**UE5 uses Chaos** (Epic's in-house physics engine)

### Deprecated PhysX APIs

❌ **DO NOT USE** (These will cause compilation errors in UE5):

```cpp
// WRONG - PhysX-specific APIs removed in UE5
#include "PhysXPublic.h"
#include "PhysXIncludes.h"

PxScene* PhysXScene;
PxRigidDynamic* RigidBody;
PxMaterial* PhysicsMaterial;

// PhysX-specific functions
GetWorld()->GetPhysicsScene()->GetPxScene();
```

### ✅ UE5 Chaos Equivalents

```cpp
// CORRECT - UE5 Chaos API
#include "Physics/PhysicsInterfaceCore.h"
#include "Chaos/ChaosEngineInterface.h"

// Use Unreal's abstracted physics interface
FPhysicsActorHandle ActorHandle;
FPhysicsInterface::GetActorReference(ActorHandle, PrimitiveComponent);

// Chaos-specific (when needed)
Chaos::FRigidBodyHandle_Internal* RigidBody;
```

### Common PhysX → Chaos Migrations

| PhysX (UE4) | Chaos (UE5) | Notes |
|-------------|-------------|-------|
| `PxScene` | `FPhysScene` | Use Unreal's abstraction |
| `PxRigidDynamic` | `FPhysicsActorHandle` | Handle-based system |
| `PxMaterial` | `UPhysicalMaterial` | Unreal's material system |
| `GetPxScene()` | `GetPhysicsScene()` | Returns `FPhysScene*` |
| `PxVec3` | `FVector` | Use Unreal types |
| `PxQuat` | `FQuat` | Use Unreal types |

### ⚠️ Red Flags: PhysX Hallucination Indicators

If you see yourself about to write:
- `Px` prefix (e.g., `PxScene`, `PxRigidDynamic`)
- `#include "PhysX..."`
- `GetPxScene()`
- Direct PhysX API calls

**STOP and verify:**
1. Search project for PhysX usage: `grep -r "PxScene" --include="*.cpp"`
2. If no results, assume UE5 Chaos
3. Use Unreal's abstracted physics interface instead

### Correct UE5 Physics Patterns

```cpp
// Get physics scene
FPhysScene* PhysScene = GetWorld()->GetPhysicsScene();

// Apply force to component
UPrimitiveComponent* Primitive = GetComponentByClass<UPrimitiveComponent>();
if (Primitive && Primitive->IsSimulatingPhysics())
{
    Primitive->AddForce(FVector(0, 0, 1000.0f));
}

// Raycast
FHitResult HitResult;
FCollisionQueryParams QueryParams;
GetWorld()->LineTraceSingleByChannel(
    HitResult,
    Start,
    End,
    ECC_Visibility,
    QueryParams
);

// Access physics material
UPhysicalMaterial* PhysMat = Primitive->GetBodyInstance()->GetSimplePhysicalMaterial();
```

---

## 3. Enhanced Input System (UE5.1+)

### The Drift

**UE4 Input System:**
```cpp
// OLD - Legacy input binding
void AMyCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
    PlayerInputComponent->BindAction("Jump", IE_Pressed, this, &ACharacter::Jump);
    PlayerInputComponent->BindAxis("MoveForward", this, &AMyCharacter::MoveForward);
}
```

**UE5 Enhanced Input:**
```cpp
// NEW - Enhanced Input System
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputActionValue.h"

void AMyCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
    if (UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(PlayerInputComponent))
    {
        EnhancedInput->BindAction(JumpAction, ETriggerEvent::Triggered, this, &ACharacter::Jump);
        EnhancedInput->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AMyCharacter::Move);
    }
}

void AMyCharacter::Move(const FInputActionValue& Value)
{
    FVector2D MovementVector = Value.Get<FVector2D>();
    // Handle movement
}
```

### ⚠️ Verification Strategy

1. Check project settings: Does the project use Enhanced Input?
2. Search for existing input code: `grep -r "EnhancedInput" --include="*.cpp"`
3. **Ask the user**: "Are you using the Enhanced Input System (UE5.1+) or legacy input?"

---

## 4. Geometry Script API (UE5.1+)

### The Drift

**UE4:** No runtime mesh manipulation API (required custom C++ or ProceduralMeshComponent)

**UE5.1+:** Geometry Script API for runtime mesh editing

```cpp
// NEW in UE5.1+
#include "GeometryScript/MeshPrimitiveFunctions.h"
#include "GeometryScript/MeshBasicEditFunctions.h"

UDynamicMesh* DynamicMesh = NewObject<UDynamicMesh>();
UGeometryScriptLibrary_MeshPrimitiveFunctions::AppendBox(
    DynamicMesh,
    FGeometryScriptPrimitiveOptions(),
    FTransform::Identity,
    100.0f, 100.0f, 100.0f
);
```

### ⚠️ Don't Hallucinate This API

If the user is on UE5.0 or earlier, this API **does not exist**. Verify version before suggesting Geometry Script.

---

## 5. World Partition (UE5+)

### The Drift

**UE4:** Level streaming with manual setup
**UE5:** World Partition system with automatic streaming

### Don't Assume World Partition

```cpp
// UE5 World Partition API
#include "WorldPartition/WorldPartition.h"

// This may not exist in UE4 projects or UE5 projects not using World Partition
UWorldPartition* WorldPartition = GetWorld()->GetWorldPartition();
```

### ⚠️ Verification Required

World Partition is **opt-in** even in UE5. Check if the project uses it before suggesting World Partition APIs.

---

## 6. Nanite and Lumen (UE5+)

### The Drift

**UE4:** Traditional rendering pipeline
**UE5:** Nanite (virtualized geometry) and Lumen (dynamic global illumination)

### Don't Assume These Features

```cpp
// UE5-specific rendering features
StaticMeshComponent->bEvaluateWorldPositionOffset = true; // Nanite-related
```

These features:
- Only exist in UE5
- May not be enabled in all UE5 projects
- Have hardware requirements

### ⚠️ Verification Required

Before suggesting Nanite/Lumen-specific code, verify the project uses these features.

---

## 7. Common Module/Plugin Changes

### Modules Renamed or Restructured

| UE4 Module | UE5 Equivalent | Notes |
|------------|----------------|-------|
| `PhysX` | Removed | Use Chaos or abstracted APIs |
| `ApexDestruction` | `ChaosDestruction` | Destruction system changed |
| `UMG` | `UMG` | Same, but some widgets changed |
| `AIModule` | `AIModule` | Mostly same |
| `HeadMountedDisplay` | `HeadMountedDisplay` | XR APIs restructured in UE5 |
| `ProceduralMeshComponent` | `GeometryScript` (UE5.1+) | For runtime mesh operations |

### ⚠️ Include Path Changes

Some includes have moved between versions. If you get "file not found":
1. Search for the header: `find . -name "HeaderName.h"`
2. Check if the module still exists
3. Look for migration notes in project

---

## 8. Blueprint Function Library Changes

### Deprecated Functions

Some Blueprint function libraries have changed:

```cpp
// UE4 - Some functions deprecated
UKismetSystemLibrary::PrintString(...);  // Still exists

// UE5 - Some new functions added
UKismetSystemLibrary::GetPlatformUserName();  // New in UE5
```

### ⚠️ Don't Assume Function Availability

If suggesting a specific Blueprint library function:
1. Verify it exists in the target UE version
2. Check the documentation
3. Let the compiler tell you if it's missing

---

## 9. Slate UI Changes

### The Drift

Slate (Unreal's low-level UI framework) has had internal changes, but most high-level APIs remain stable.

### ⚠️ Rare Hallucination Zone

Slate is complex and version-specific. If working with Slate:
1. Check existing Slate code in the project
2. Verify widget availability
3. Don't assume internal Slate structures

---

## 10. Networking and Replication Changes

### Iris Replication System (UE5.2+)

**UE5.2+** introduced Iris, a new replication system.

```cpp
// Traditional replication (still works)
UPROPERTY(Replicated)
float Health;

// Iris-specific features (UE5.2+)
// Advanced replication features
```

### ⚠️ Verification Required

Iris is opt-in and version-specific. Don't assume it's available.

---

## Verification Protocol

### Before Generating UE Code

```
□ Have I verified the UE version (UE4 vs UE5)?
□ Am I using TObjectPtr for UPROPERTY member variables (UE5)?
□ Am I avoiding PhysX APIs (UE5)?
□ Am I using the correct input system (Legacy vs Enhanced)?
□ Have I checked if version-specific features are available?
□ When uncertain, have I asked the user or searched the project?
```

### Red Flags: Stop and Verify

🚨 **Immediate verification required if you're about to write:**

- `Px` prefix (PhysX) → Check if UE5
- Raw `T*` for UPROPERTY → Consider `TObjectPtr<T>` for UE5
- Legacy input binding → Check if Enhanced Input is used
- Version-specific APIs (Geometry Script, World Partition) → Verify version
- Deprecated modules (ApexDestruction) → Check for Chaos equivalent

---

## Quick Decision Tree

```
Is this a UE5 project?
├─ YES
│  ├─ Use TObjectPtr<T> for UPROPERTY members
│  ├─ Use Chaos physics APIs (not PhysX)
│  ├─ Check if Enhanced Input is enabled
│  └─ Verify version-specific features (5.1, 5.2, 5.3, etc.)
│
└─ NO (UE4)
   ├─ Use raw T* pointers
   ├─ PhysX may be available (but check version)
   └─ Use legacy input system
```

---

## When in Doubt: Search and Ask

### Search Strategies

```bash
# Check for TObjectPtr usage (indicates UE5)
grep -r "TObjectPtr" --include="*.h"

# Check for PhysX (indicates UE4 or legacy code)
grep -r "PxScene\|PhysX" --include="*.cpp"

# Check for Enhanced Input
grep -r "EnhancedInput" --include="*.cpp"

# Find Unreal Engine version in project
grep -r "EngineVersion" --include="*.uproject"
```

### Ask the User

When uncertain about version-specific features:
- "Are you using UE5 or UE4?"
- "Does your project use the Enhanced Input System?"
- "Should I use `TObjectPtr` for member variables?"
- "Is World Partition enabled in your project?"

---

## Summary: The Golden Rules

1. **Default to UE5** unless told otherwise
2. **Use `TObjectPtr<T>`** for UPROPERTY members in UE5
3. **Never use PhysX APIs** in UE5 (use Chaos or abstracted APIs)
4. **Verify version-specific features** before suggesting them
5. **Search the project** for existing patterns
6. **Ask the user** when uncertain about versions or features
7. **Let the compiler guide you** - compilation errors reveal API drift
8. **Use `MoveTemp()` instead of `std::move()`** in UE codebases for consistency
9. **Use Enhanced Input** for new UE5.1+ projects (verify first)
10. **Check `ue5_version_features.md`** for version-specific API availability

---

## Common Hallucination Patterns to Avoid

| Hallucination | Reality | Fix |
|---------------|---------|-----|
| Using `PxScene` in UE5 | PhysX removed | Use `FPhysScene` |
| Raw `T*` everywhere in UE5 | `TObjectPtr<T>` preferred | Use `TObjectPtr<T>` for members |
| Assuming Enhanced Input | May use legacy input | Verify first |
| Using UE5.3 features in UE5.0 | Version mismatch | Check version |
| Assuming Nanite/Lumen | May be disabled | Verify project settings |

---

## Cross-References

- For version-specific features (5.0-5.4): See `ue5_version_features.md`
- For macro usage and specifiers: See `unreal_engine_macro_reference.md`
- For smart pointer types: See `unreal_smart_pointers.md`
- For Blueprint integration: See `blueprint_integration.md`
- For networking patterns: See `networking_patterns.md`

---

*This guide must be consulted when working with Unreal C++ to avoid API drift hallucinations.*
