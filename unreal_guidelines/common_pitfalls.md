# Unreal Engine Common Pitfalls & Compilation Errors Guide

A comprehensive database of common compilation errors, runtime crashes, and their solutions. Designed for LLM hallucination prevention.

---

## Table of Contents

1. [Compilation Errors Database](#compilation-errors-database)
2. [Linker Errors](#linker-errors)
3. [Unreal Header Tool (UHT) Errors](#unreal-header-tool-uht-errors)
4. [Runtime Crash Scenarios](#runtime-crash-scenarios)
5. [Memory and Lifetime Issues](#memory-and-lifetime-issues)
6. [Blueprint-Related Pitfalls](#blueprint-related-pitfalls)
7. [Build System Pitfalls](#build-system-pitfalls)
8. [Debugging Strategies](#debugging-strategies)

---

## Compilation Errors Database

### 1. "GENERATED_BODY must be the first line"

**Error:** `GENERATED_BODY() must be the first statement in the class body`

❌ **Cause:**
```cpp
UCLASS()
class UMyClass : public UObject
{
public:          // WRONG: access specifier before GENERATED_BODY
    GENERATED_BODY()
};
```

✅ **Fix:**
```cpp
UCLASS()
class UMyClass : public UObject
{
    GENERATED_BODY()

public:
    UMyClass();
};
```

### 2. "Unrecognized type" for Forward Declarations

**Error:** `error: variable has incomplete type 'UMyComponent'`

❌ **Cause:**
```cpp
// Header
class UMyComponent;  // Forward declaration

void AMyActor::BeginPlay()
{
    MyComponent->DoSomething();  // ERROR: Incomplete type, needs full include
}
```

✅ **Fix:**
```cpp
// Add full include in .cpp file
#include "Components/MyComponent.h"

void AMyActor::BeginPlay()
{
    MyComponent->DoSomething();  // OK: full type known
}
```

### 3. "No matching function for call to 'CreateDefaultSubobject'"

**Error:** `no matching function for call to 'CreateDefaultSubobject<UStaticMeshComponent>'`

❌ **Cause:**
```cpp
void AMyActor::BeginPlay()
{
    // WRONG: CreateDefaultSubobject only works in constructors
    MeshComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
}
```

✅ **Fix:**
```cpp
// Constructor
AMyActor::AMyActor()
{
    MeshComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
}

// For runtime creation, use NewObject + RegisterComponent
void AMyActor::AddComponent()
{
    UStaticMeshComponent* NewComp = NewObject<UStaticMeshComponent>(this);
    NewComp->SetupAttachment(RootComponent);
    NewComp->RegisterComponent();
}
```

### 4. "Cannot convert TObjectPtr<T> to T*"

**Error:** `cannot convert 'TObjectPtr<UStaticMeshComponent>' to 'UStaticMeshComponent*'`

❌ **Cause:**
```cpp
// Function expects raw pointer but TObjectPtr passed
void SomeFunction(UStaticMeshComponent* Comp);

UPROPERTY()
TObjectPtr<UStaticMeshComponent> MeshComp;

SomeFunction(MeshComp);  // May fail in some contexts
```

✅ **Fix:**
```cpp
// TObjectPtr has implicit conversion, but if it fails:
SomeFunction(MeshComp.Get());

// Or for function parameters, always use raw pointers
void SomeFunction(UStaticMeshComponent* Comp);  // Correct parameter type
```

### 5. "UPROPERTY on local variable"

**Error:** `UPROPERTY is not allowed on local variables`

❌ **Cause:**
```cpp
void AMyActor::BeginPlay()
{
    UPROPERTY(EditAnywhere)  // WRONG: Can't use on locals
    float LocalVar = 10.0f;
}
```

✅ **Fix:**
```cpp
// UPROPERTY goes on class member variables only
UCLASS()
class AMyActor : public AActor
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, Category = "Settings")
    float MyVar = 10.0f;
};
```

### 6. "Private member with BlueprintReadWrite"

**Error:** `BlueprintReadWrite should not be used on a private member variable`

❌ **Cause:**
```cpp
private:
    UPROPERTY(BlueprintReadWrite)  // ERROR
    float Health;
```

✅ **Fix Options:**
```cpp
// Option 1: Make public/protected
public:
    UPROPERTY(BlueprintReadWrite, Category = "Stats")
    float Health;

// Option 2: AllowPrivateAccess meta
private:
    UPROPERTY(BlueprintReadWrite, Category = "Stats", meta = (AllowPrivateAccess = "true"))
    float Health;
```

### 7. "Super class mismatch"

**Error:** `Super class of X does not match with the declared super class`

❌ **Cause:**
```cpp
// Header says AActor, but .generated.h expects different parent
UCLASS()
class AMyActor : public ACharacter  // Changed from AActor
{
    GENERATED_BODY()
};
// But old .generated.h still cached
```

✅ **Fix:** Clean and rebuild:
```bash
# Delete Intermediate folder and rebuild
rm -rf Intermediate/
# Rebuild project
```

### 8. "Replicated property without GetLifetimeReplicatedProps"

**Error:** `error: replicated property 'Health' not registered in GetLifetimeReplicatedProps`

❌ **Cause:**
```cpp
UPROPERTY(Replicated)
float Health;
// Missing GetLifetimeReplicatedProps override
```

✅ **Fix:**
```cpp
// Header
virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

// Source
#include "Net/UnrealNetwork.h"

void AMyActor::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AMyActor, Health);
}
```

### 9. "Module not found" for Plugin Dependencies

**Error:** `error: module 'EnhancedInput' not found`

❌ **Cause:** Missing module dependency in Build.cs.

✅ **Fix:**
```csharp
// MyProject.Build.cs
PublicDependencyModuleNames.AddRange(new string[] {
    "Core",
    "CoreUObject",
    "Engine",
    "InputCore",
    "EnhancedInput"  // Add the missing module
});
```

### 10. "TSharedPtr with UObject"

**Error:** `static_assert failed: TSharedPtr and TSharedRef must not be used with UObject types`

❌ **Cause:**
```cpp
TSharedPtr<UMyObject> Ptr;  // UMyObject derives from UObject
```

✅ **Fix:**
```cpp
// For UObjects, use raw pointers with UPROPERTY
UPROPERTY()
TObjectPtr<UMyObject> Ptr;  // UE5

// Or raw pointer
UPROPERTY()
UMyObject* Ptr;  // UE4/UE5
```

---

## Linker Errors

### 1. "Undefined reference to constructor"

**Error:** `undefined reference to 'AMyActor::AMyActor()'`

❌ **Cause:** Constructor declared in .h but not defined in .cpp.

✅ **Fix:**
```cpp
// MyActor.cpp
AMyActor::AMyActor()
{
    PrimaryActorTick.bCanEverTick = false;
}
```

### 2. "Unresolved external symbol _Implementation"

**Error:** `unresolved external symbol ServerDoSomething_Implementation`

❌ **Cause:** RPC declared but `_Implementation` body missing.

✅ **Fix:**
```cpp
void AMyActor::ServerDoSomething_Implementation()
{
    // Implementation body
}
```

### 3. "Multiple definition of"

**Error:** `multiple definition of 'AMyActor::MyFunction()'`

❌ **Cause:** Function defined in header (not inline/template) and included in multiple .cpp files.

✅ **Fix:** Move definition to .cpp file, or make inline:
```cpp
// Header: declare only
void MyFunction();

// OR inline in header
FORCEINLINE void MyFunction() { /* small body */ }
```

---

## Unreal Header Tool (UHT) Errors

### 1. "Unknown specifier"

**Error:** `Unknown specifier 'BlueprintVisible'`

❌ **Cause:** Using hallucinated specifiers.

✅ **Fix:** Refer to valid specifier list:
- Properties: `EditAnywhere`, `VisibleAnywhere`, `BlueprintReadOnly`, `BlueprintReadWrite`
- Functions: `BlueprintCallable`, `BlueprintPure`, `BlueprintNativeEvent`

### 2. "Missing GENERATED_BODY()"

**Error:** `Expected GENERATED_BODY() or GENERATED_UCLASS_BODY() at start of class`

✅ **Fix:** Add `GENERATED_BODY()` as the first line inside the class body.

### 3. "Duplicate specifiers"

**Error:** `Duplicate specifier 'EditAnywhere' found`

❌ **Cause:**
```cpp
UPROPERTY(EditAnywhere, EditAnywhere)  // Duplicate
```

### 4. "EditAnywhere and VisibleAnywhere conflict"

**Error:** `Specifiers 'EditAnywhere' and 'VisibleAnywhere' are incompatible`

❌ **Cause:**
```cpp
UPROPERTY(EditAnywhere, VisibleAnywhere)  // Conflicting
```

✅ **Fix:** Choose one: `EditAnywhere` (editable) OR `VisibleAnywhere` (read-only in editor).

---

## Runtime Crash Scenarios

### 1. Null Pointer Access

**Scenario:** Accessing a component or actor that wasn't properly initialized.

❌ **Crash Pattern:**
```cpp
void AMyActor::BeginPlay()
{
    Super::BeginPlay();
    
    // Crash if HealthComponent was not created
    HealthComponent->SetMaxHealth(100.0f);
    
    // Crash if PlayerController not yet available
    APlayerController* PC = GetWorld()->GetFirstPlayerController();
    PC->SetViewTarget(this);
}
```

✅ **Prevention:**
```cpp
void AMyActor::BeginPlay()
{
    Super::BeginPlay();
    
    if (HealthComponent)
    {
        HealthComponent->SetMaxHealth(100.0f);
    }
    
    if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
    {
        PC->SetViewTarget(this);
    }
}
```

### 2. Accessing Destroyed Actor

**Scenario:** Keeping a raw pointer to an actor that gets destroyed.

❌ **Crash Pattern:**
```cpp
UPROPERTY()
AActor* TargetActor;

void AMyActor::Tick(float DeltaTime)
{
    // Crash if TargetActor was destroyed
    FVector TargetLoc = TargetActor->GetActorLocation();
}
```

✅ **Prevention:**
```cpp
UPROPERTY()
TObjectPtr<AActor> TargetActor;

void AMyActor::Tick(float DeltaTime)
{
    if (IsValid(TargetActor))
    {
        FVector TargetLoc = TargetActor->GetActorLocation();
    }
    else
    {
        TargetActor = nullptr;
        SetActorTickEnabled(false);
    }
}

// Or use TWeakObjectPtr for non-owning references
TWeakObjectPtr<AActor> WeakTarget;

if (WeakTarget.IsValid())
{
    WeakTarget->GetActorLocation();
}
```

### 3. Timer Callback on Destroyed Object

**Scenario:** Timer fires after the owning actor is destroyed.

❌ **Crash Pattern:**
```cpp
void AMyActor::BeginPlay()
{
    FTimerHandle Handle;
    GetWorldTimerManager().SetTimer(Handle, this, &AMyActor::OnTimer, 5.0f, false);
    // If actor destroyed before 5 seconds, callback crashes
}
```

✅ **Prevention:**
```cpp
void AMyActor::BeginPlay()
{
    Super::BeginPlay();
    GetWorldTimerManager().SetTimer(TimerHandle, this, &AMyActor::OnTimer, 5.0f, false);
}

void AMyActor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    GetWorldTimerManager().ClearTimer(TimerHandle);
    Super::EndPlay(EndPlayReason);
}
```

### 4. Division by Zero

**Scenario:** Dividing by a value that can be zero.

❌ **Crash Pattern:**
```cpp
float Percent = CurrentHealth / MaxHealth;  // Crash if MaxHealth == 0
float Average = TotalDamage / HitCount;     // Crash if HitCount == 0
```

✅ **Prevention:**
```cpp
float Percent = MaxHealth > 0.0f ? CurrentHealth / MaxHealth : 0.0f;
float Average = HitCount > 0 ? TotalDamage / static_cast<float>(HitCount) : 0.0f;

// Or use FMath::SafeDivide (UE utility, if available in your version)
```

### 5. Cast Failure Without Check

**Scenario:** Assuming Cast<> always succeeds.

❌ **Crash Pattern:**
```cpp
AMyCharacter* Character = Cast<AMyCharacter>(OtherActor);
Character->TakeDamage(10.0f);  // Crash if OtherActor is not AMyCharacter
```

✅ **Prevention:**
```cpp
if (AMyCharacter* Character = Cast<AMyCharacter>(OtherActor))
{
    Character->TakeDamage(10.0f);
}
```

### 6. Array Index Out of Bounds

**Scenario:** Accessing TArray without bounds checking.

❌ **Crash Pattern:**
```cpp
FString FirstItem = MyArray[0];  // Crash if array is empty
FString Item = MyArray[Index];    // Crash if Index >= Num()
```

✅ **Prevention:**
```cpp
if (MyArray.Num() > 0)
{
    FString FirstItem = MyArray[0];
}

if (MyArray.IsValidIndex(Index))
{
    FString Item = MyArray[Index];
}
```

### 7. Accessing World During Construction

**Scenario:** Calling GetWorld() in the constructor.

❌ **Crash Pattern:**
```cpp
AMyActor::AMyActor()
{
    UWorld* World = GetWorld();  // Returns nullptr
    World->SpawnActor(...);     // CRASH: null dereference
}
```

✅ **Prevention:** Defer world access to BeginPlay or later.

### 8. Garbage Collection of Unreferenced UObjects

**Scenario:** Creating a UObject without storing it in a UPROPERTY.

❌ **Crash Pattern:**
```cpp
UMyObject* Obj = NewObject<UMyObject>();
// No UPROPERTY reference to Obj
// ... later, after GC runs ...
Obj->DoSomething();  // CRASH: Obj was garbage collected
```

✅ **Prevention:**
```cpp
// Store in a UPROPERTY member
UPROPERTY()
TObjectPtr<UMyObject> MyObj;

void AMyActor::BeginPlay()
{
    MyObj = NewObject<UMyObject>(this);
    // MyObj is now protected from GC
}
```

---

## Memory and Lifetime Issues

### Dangling Delegate Bindings

❌ **Problem:** Delegate bound to a destroyed object.
```cpp
void AMyActor::BeginPlay()
{
    OtherActor->OnDeath.AddDynamic(this, &AMyActor::HandleDeath);
    // If OtherActor is destroyed and recreated, old binding dangles
}
```

✅ **Prevention:**
```cpp
void AMyActor::BeginPlay()
{
    if (IsValid(OtherActor))
    {
        OtherActor->OnDeath.AddDynamic(this, &AMyActor::HandleDeath);
    }
}

void AMyActor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if (IsValid(OtherActor))
    {
        OtherActor->OnDeath.RemoveDynamic(this, &AMyActor::HandleDeath);
    }
    Super::EndPlay(EndPlayReason);
}
```

### Circular References

❌ **Problem:** Two UObjects referencing each other via UPROPERTY prevent GC.

✅ **Prevention:** Use `TWeakObjectPtr` for non-owning references:
```cpp
// Owner holds strong reference
UPROPERTY()
TObjectPtr<UChildComponent> Child;

// Child holds weak reference back
TWeakObjectPtr<AActor> OwnerRef;
```

---

## Blueprint-Related Pitfalls

### 1. Hot Reload Corruption

**Problem:** Hot reload (Ctrl+Shift+B in editor) can corrupt Blueprint instances.

**Prevention:** Use Live Coding (Ctrl+Alt+F11) in UE5, or close editor before rebuilding.

### 2. Blueprint Compilation After C++ Changes

**Problem:** After changing C++ base class, Blueprint subclasses may have stale data.

**Prevention:** After significant C++ changes:
1. Close Unreal Editor
2. Delete `Intermediate/` and `Saved/` folders
3. Rebuild
4. Re-open editor and recompile Blueprints

### 3. UPROPERTY Default Values in Constructor vs Blueprint

**Problem:** Constructor defaults can be overridden by Blueprint defaults, confusing initialization.

**Rule:** Set defaults in constructor. Blueprint defaults override constructor defaults.

---

## Build System Pitfalls

### 1. Missing Module Dependencies

**Symptom:** "Unresolved external symbol" for engine types.

**Fix:** Add module to Build.cs:
```csharp
PublicDependencyModuleNames.AddRange(new string[] {
    "Core", "CoreUObject", "Engine", "InputCore",
    "UMG", "Slate", "SlateCore",  // For UI
    "AIModule",                    // For AI
    "NavigationSystem",            // For navmesh
    "PhysicsCore",                 // For physics
    "EnhancedInput",               // For Enhanced Input
    "Niagara"                      // For Niagara particles
});
```

### 2. Include Order Issues

**Symptom:** Cryptic compilation errors from header inclusion order.

**Rule:** Always include own header first in .cpp:
```cpp
#include "MyActor.h"  // ALWAYS FIRST
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
```

### 3. PCH (Precompiled Header) Issues

**Symptom:** "Cannot open include file" for standard engine headers.

**Fix:** Ensure `PrivatePCHHeaderFile` is set in Build.cs if using PCH:
```csharp
PrivatePCHHeaderFile = "MyProject.h";
```

---

## Debugging Strategies

### Essential Console Commands

```
// Logging
log LogTemp Warning      // Set log verbosity
log list                 // List all log categories

// Actor debugging
DisplayAll AMyActor Health  // Display property on all instances
show collision           // Visualize collision
show bounds              // Show bounding boxes

// Network debugging
net.ListNetDrivers       // List network drivers
net.DumpRelevantActors   // Show relevant actors
```

### Logging Best Practices

```cpp
// Declare custom log category
DECLARE_LOG_CATEGORY_EXTERN(LogMyGame, Log, All);
DEFINE_LOG_CATEGORY(LogMyGame);

// Usage
UE_LOG(LogMyGame, Display, TEXT("Player spawned at %s"), *Location.ToString());
UE_LOG(LogMyGame, Warning, TEXT("Health below threshold: %.1f"), Health);
UE_LOG(LogMyGame, Error, TEXT("Failed to spawn actor of class %s"), *ClassName);

// Conditional logging (only in non-shipping builds)
#if !UE_BUILD_SHIPPING
    UE_LOG(LogMyGame, Verbose, TEXT("Debug: Frame %d, Delta %.4f"), GFrameCounter, DeltaTime);
#endif
```

### Assert Macros

```cpp
// Fatal assertion (crashes in all builds)
check(Pointer != nullptr);           // Crash if null
checkf(Value > 0, TEXT("Value must be positive, got %d"), Value);

// Soft assertion (logs error but doesn't crash)
ensure(Pointer != nullptr);          // Log + continue
ensureMsgf(Value > 0, TEXT("Value must be positive"));

// Verify (always evaluates expression, asserts in debug)
verify(ImportantFunction());         // Expression always runs
```

---

## Quick Reference: Error → Solution

| Error Pattern | Likely Cause | Solution |
|--------------|-------------|----------|
| `GENERATED_BODY must be first` | Code before macro | Move GENERATED_BODY() to first line |
| `incomplete type` | Forward declaration used where full type needed | Add #include in .cpp |
| `unresolved external` | Missing .cpp implementation | Add function body in .cpp |
| `unknown specifier` | Hallucinated UPROPERTY/UFUNCTION specifier | Use valid specifiers |
| `private member with Blueprint` | Private + BlueprintReadWrite | Add AllowPrivateAccess meta |
| `TSharedPtr with UObject` | Smart pointer on GC'd type | Use UPROPERTY + raw/TObjectPtr |
| `module not found` | Missing Build.cs dependency | Add to PublicDependencyModuleNames |
| nullptr crash in constructor | GetWorld() in constructor | Move to BeginPlay |
| Crash after Destroy() | Using actor after destruction | Check IsValid() first |
| GC crash | UObject not referenced by UPROPERTY | Store in UPROPERTY member |

---

*This guide must be consulted when diagnosing compilation errors or runtime crashes in Unreal Engine projects.*
