# Unreal Engine Blueprint Integration Guide

A comprehensive reference for exposing C++ to Blueprints effectively, Blueprint/C++ interop patterns, and common pitfalls. Designed for LLM hallucination prevention.

---

## Table of Contents

1. [Exposing Classes to Blueprints](#exposing-classes-to-blueprints)
2. [Exposing Properties](#exposing-properties)
3. [Exposing Functions](#exposing-functions)
4. [Blueprint Events and Overrides](#blueprint-events-and-overrides)
5. [Blueprint Function Libraries](#blueprint-function-libraries)
6. [Delegates and Events for Blueprints](#delegates-and-events-for-blueprints)
7. [Data Assets and Data Tables](#data-assets-and-data-tables)
8. [Common Hallucinations](#common-hallucinations)
9. [Verification Checklist](#verification-checklist)

---

## Exposing Classes to Blueprints

### UCLASS Specifiers for Blueprint Access

| Specifier | Effect |
|-----------|--------|
| `Blueprintable` | Can be subclassed in Blueprint |
| `BlueprintType` | Can be used as a variable type in Blueprints |
| `NotBlueprintable` | Cannot be subclassed in Blueprint |
| `Abstract` | Cannot be instantiated (only subclassed) |

### Class Setup Patterns

❌ **WRONG: Missing API macro or wrong specifiers**
```cpp
// WRONG: Missing MODULENAME_API - not exported for Blueprint use
UCLASS(Blueprintable)
class UMyComponent : public UActorComponent
{
    GENERATED_BODY()
};

// WRONG: BlueprintType alone doesn't allow subclassing
UCLASS(BlueprintType)
class UMyBaseClass : public UObject
{
    GENERATED_BODY()
};
```

✅ **CORRECT: Proper Blueprint-ready class**
```cpp
// Full Blueprint support: can be subclassed AND used as variable type
UCLASS(Blueprintable, BlueprintType)
class MYGAME_API UMyComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UMyComponent();

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings")
    float Speed;

    UFUNCTION(BlueprintCallable, Category = "Movement")
    void MoveForward(float Distance);
};
```

### Actor Classes

```cpp
// Actor intended for Blueprint subclassing
UCLASS(Blueprintable)
class MYGAME_API AMyBaseEnemy : public ACharacter
{
    GENERATED_BODY()

public:
    AMyBaseEnemy();

protected:
    // Components editable in Blueprint subclass defaults
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
    TObjectPtr<UStaticMeshComponent> MeshComponent;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Stats")
    float MaxHealth;

    // Override in Blueprint
    UFUNCTION(BlueprintNativeEvent, Category = "AI")
    void OnAlerted(AActor* AlertSource);
};
```

---

## Exposing Properties

### Property Specifier Combinations

| Goal | Specifiers | Notes |
|------|-----------|-------|
| Editable everywhere, read/write in BP | `EditAnywhere, BlueprintReadWrite` | Most common for gameplay values |
| Editable in defaults only, read in BP | `EditDefaultsOnly, BlueprintReadOnly` | Class configuration (MaxHealth) |
| Visible but not editable, readable in BP | `VisibleAnywhere, BlueprintReadOnly` | Components, computed values |
| Not in editor, read/write in BP | `BlueprintReadWrite` | Runtime-only Blueprint access |
| Private with BP access | `BlueprintReadOnly, meta=(AllowPrivateAccess="true")` | Encapsulated access |

### Complete Property Examples

```cpp
UCLASS(Blueprintable, BlueprintType)
class MYGAME_API AMyCharacter : public ACharacter
{
    GENERATED_BODY()

public:
    // Fully editable and accessible in Blueprints
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stats")
    float Health;

    // Editable only in class defaults, read-only in Blueprint graphs
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Stats")
    float MaxHealth;

    // Component: visible in editor, readable in Blueprints
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
    TObjectPtr<UStaticMeshComponent> Mesh;

    // Clamped value with metadata
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stats",
        meta = (ClampMin = "0.0", ClampMax = "100.0", UIMin = "0.0", UIMax = "100.0"))
    float Armor;

    // Array exposed to Blueprints
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Inventory")
    TArray<FName> InventoryItems;

    // Map exposed to Blueprints
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stats")
    TMap<FName, float> StatModifiers;

    // Subclass picker in editor
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Spawning")
    TSubclassOf<AActor> ProjectileClass;

    // Soft reference (doesn't force-load the asset)
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets")
    TSoftObjectPtr<UStaticMesh> LazyLoadedMesh;

private:
    // Private with Blueprint access via meta tag
    UPROPERTY(BlueprintReadOnly, Category = "Internal",
        meta = (AllowPrivateAccess = "true"))
    bool bIsAlive;
};
```

### Useful Meta Specifiers

| Meta Tag | Purpose | Example |
|----------|---------|---------|
| `ClampMin/ClampMax` | Restrict numeric range | `meta=(ClampMin="0", ClampMax="100")` |
| `UIMin/UIMax` | Slider range in editor | `meta=(UIMin="0", UIMax="1")` |
| `AllowPrivateAccess` | Allow BP access to private members | `meta=(AllowPrivateAccess="true")` |
| `DisplayName` | Custom display name | `meta=(DisplayName="Hit Points")` |
| `ToolTip` | Hover tooltip | `meta=(ToolTip="Current health value")` |
| `EditCondition` | Conditional editability | `meta=(EditCondition="bIsEnabled")` |
| `MakeStructureDefaultValue` | Struct default in BP | Used with USTRUCT properties |
| `ExposeOnSpawn` | Expose to SpawnActor node | `meta=(ExposeOnSpawn="true")` |

---

## Exposing Functions

### Function Specifier Reference

| Specifier | Effect | Use Case |
|-----------|--------|----------|
| `BlueprintCallable` | Callable from Blueprint | Most C++ functions |
| `BlueprintPure` | No side effects, no exec pin | Getters, math, queries |
| `BlueprintImplementableEvent` | Implemented in Blueprint only | Blueprint-only events |
| `BlueprintNativeEvent` | Default C++ impl, overridable in BP | Extensible behavior |
| `CallInEditor` | Callable from editor details panel | Debug/setup tools |

### BlueprintCallable Functions

```cpp
// Standard callable function
UFUNCTION(BlueprintCallable, Category = "Combat")
void TakeDamage(float DamageAmount, AActor* DamageCauser);

// With return value
UFUNCTION(BlueprintCallable, Category = "Stats")
float GetHealthPercent() const;

// With output parameters (become output pins in Blueprint)
UFUNCTION(BlueprintCallable, Category = "Targeting")
bool FindTarget(float SearchRadius, AActor*& OutTarget, FVector& OutTargetLocation);

// Static function (accessible without object reference)
UFUNCTION(BlueprintCallable, Category = "Utilities", meta = (WorldContext = "WorldContextObject"))
static AMyActor* SpawnMyActor(UObject* WorldContextObject, FVector Location);
```

### BlueprintPure Functions

❌ **WRONG: Impure function marked as Pure**
```cpp
// WRONG: Has side effects but marked Pure
UFUNCTION(BlueprintPure)
float ConsumeAmmo()
{
    Ammo--;  // Side effect!
    return Ammo;
}

// WRONG: Non-const Pure function
UFUNCTION(BlueprintPure)
float GetHealth()  // Missing const
{
    return Health;
}
```

✅ **CORRECT: Pure functions are const with no side effects**
```cpp
UFUNCTION(BlueprintPure, Category = "Stats")
float GetHealth() const { return Health; }

UFUNCTION(BlueprintPure, Category = "Stats")
float GetHealthPercent() const { return MaxHealth > 0.0f ? Health / MaxHealth : 0.0f; }

UFUNCTION(BlueprintPure, Category = "Stats")
bool IsAlive() const { return Health > 0.0f; }

UFUNCTION(BlueprintPure, Category = "Math")
static float CalculateDamage(float BaseDamage, float ArmorReduction)
{
    return FMath::Max(BaseDamage - ArmorReduction, 0.0f);
}
```

---

## Blueprint Events and Overrides

### BlueprintImplementableEvent

C++ declares the event; Blueprint provides the implementation. No C++ body exists.

```cpp
// Header only - NO implementation in .cpp
UFUNCTION(BlueprintImplementableEvent, Category = "Events")
void OnLevelUp(int32 NewLevel);

UFUNCTION(BlueprintImplementableEvent, Category = "Events")
FString GetCustomName();

// Call from C++
void AMyCharacter::GainExperience(int32 XP)
{
    Experience += XP;
    if (Experience >= NextLevelXP)
    {
        Level++;
        OnLevelUp(Level);  // Calls Blueprint implementation
    }
}
```

### BlueprintNativeEvent

C++ provides default implementation; Blueprint can override it.

```cpp
// Header
UFUNCTION(BlueprintNativeEvent, Category = "Combat")
float CalculateDamageModifier(float BaseDamage);

// Source - Note the _Implementation suffix
float AMyCharacter::CalculateDamageModifier_Implementation(float BaseDamage)
{
    // Default C++ implementation
    return BaseDamage * (1.0f - (Armor / 100.0f));
}

// Blueprint can override this in the event graph
// If not overridden, _Implementation is called
```

❌ **WRONG: Common BlueprintNativeEvent mistakes**
```cpp
// WRONG: Missing _Implementation suffix
float AMyCharacter::CalculateDamageModifier(float BaseDamage)
{
    return BaseDamage;  // This is the THUNK, not the implementation
}

// WRONG: Trying to make BlueprintImplementableEvent have C++ body
UFUNCTION(BlueprintImplementableEvent)
void OnDeath();

void AMyCharacter::OnDeath()  // ERROR: Cannot implement BlueprintImplementableEvent
{
    // This should use BlueprintNativeEvent instead
}
```

✅ **CORRECT: Choose the right event type**
```cpp
// Use BlueprintImplementableEvent when:
// - Blueprint MUST provide the implementation
// - No sensible default exists in C++
UFUNCTION(BlueprintImplementableEvent, Category = "UI")
void OnShowTutorialPrompt(const FString& Message);

// Use BlueprintNativeEvent when:
// - C++ provides a reasonable default
// - Blueprint MAY override it
UFUNCTION(BlueprintNativeEvent, Category = "Combat")
float ModifyDamage(float IncomingDamage);
```

---

## Blueprint Function Libraries

### Creating a Blueprint Function Library

```cpp
UCLASS()
class MYGAME_API UMyBlueprintLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()

public:
    // Static functions accessible from any Blueprint
    UFUNCTION(BlueprintCallable, Category = "MyGame|Math",
        meta = (WorldContext = "WorldContextObject"))
    static FVector GetRandomPointInRadius(UObject* WorldContextObject,
        FVector Origin, float Radius);

    UFUNCTION(BlueprintPure, Category = "MyGame|Utilities")
    static FString FormatCurrency(int32 Amount);

    UFUNCTION(BlueprintCallable, Category = "MyGame|Audio",
        meta = (WorldContext = "WorldContextObject"))
    static void PlayRandomSound(UObject* WorldContextObject,
        const TArray<USoundBase*>& Sounds, FVector Location);

    // Latent action (async Blueprint node)
    UFUNCTION(BlueprintCallable, Category = "MyGame|Async",
        meta = (Latent, LatentInfo = "LatentInfo", WorldContext = "WorldContextObject"))
    static void DelayedAction(UObject* WorldContextObject,
        float Duration, FLatentActionInfo LatentInfo);
};
```

### WorldContext Pattern

❌ **WRONG: Requiring world context without meta tag**
```cpp
// WRONG: Blueprint users must manually provide WorldContextObject
UFUNCTION(BlueprintCallable)
static void SpawnEffect(UObject* WorldContextObject, FVector Location);
```

✅ **CORRECT: Use WorldContext meta to auto-provide context**
```cpp
// CORRECT: WorldContextObject is automatically provided in Blueprint
UFUNCTION(BlueprintCallable, Category = "Effects",
    meta = (WorldContext = "WorldContextObject"))
static void SpawnEffect(UObject* WorldContextObject, FVector Location);
```

---

## Delegates and Events for Blueprints

### Blueprint-Assignable Delegates

```cpp
// Declare the delegate type
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(
    FOnHealthChanged, float, NewHealth, float, MaxHealth);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(
    FOnItemPickedUp, FName, ItemID);

UCLASS(Blueprintable)
class MYGAME_API AMyCharacter : public ACharacter
{
    GENERATED_BODY()

public:
    // BlueprintAssignable: Can bind in Blueprint event graph
    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnHealthChanged OnHealthChanged;

    // BlueprintCallable + BlueprintAssignable: Can bind AND broadcast from BP
    UPROPERTY(BlueprintAssignable, BlueprintCallable, Category = "Events")
    FOnItemPickedUp OnItemPickedUp;
};

// Broadcasting from C++
void AMyCharacter::SetHealth(float NewHealth)
{
    Health = FMath::Clamp(NewHealth, 0.0f, MaxHealth);
    OnHealthChanged.Broadcast(Health, MaxHealth);
}
```

### Blueprint-Callable Delegate Operations

❌ **WRONG: Using non-dynamic delegates with Blueprints**
```cpp
// WRONG: Non-dynamic delegate cannot be exposed to Blueprint
DECLARE_MULTICAST_DELEGATE_OneParam(FOnScoreChanged, int32);

UPROPERTY(BlueprintAssignable)  // COMPILE ERROR
FOnScoreChanged OnScoreChanged;
```

✅ **CORRECT: Use DYNAMIC delegates for Blueprint**
```cpp
// CORRECT: Dynamic delegate for Blueprint exposure
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnScoreChanged, int32, NewScore);

UPROPERTY(BlueprintAssignable, Category = "Events")
FOnScoreChanged OnScoreChanged;
```

---

## Data Assets and Data Tables

### Data Assets for Blueprint Configuration

```cpp
// Reusable data container
UCLASS(BlueprintType)
class MYGAME_API UWeaponData : public UDataAsset
{
    GENERATED_BODY()

public:
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Weapon")
    FName WeaponName;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Weapon")
    float BaseDamage;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Weapon")
    float FireRate;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Weapon")
    TSubclassOf<AProjectile> ProjectileClass;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Weapon")
    TObjectPtr<USoundBase> FireSound;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Weapon")
    TObjectPtr<UAnimMontage> FireAnimation;
};

// Usage in Actor
UCLASS()
class AMyWeapon : public AActor
{
    GENERATED_BODY()

public:
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Config")
    TObjectPtr<UWeaponData> WeaponData;

    UFUNCTION(BlueprintCallable, Category = "Weapon")
    void Fire();
};
```

### Data Table Row Structs

```cpp
USTRUCT(BlueprintType)
struct FEnemyDataRow : public FTableRowBase
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    FName EnemyName;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    float Health;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    float Damage;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    TSubclassOf<ACharacter> EnemyClass;
};

// Query data table at runtime
void AMySpawner::SpawnEnemy(FName EnemyID)
{
    if (!EnemyDataTable)
    {
        return;
    }

    FEnemyDataRow* Row = EnemyDataTable->FindRow<FEnemyDataRow>(EnemyID, TEXT("SpawnEnemy"));
    if (Row)
    {
        FActorSpawnParameters SpawnParams;
        ACharacter* Enemy = GetWorld()->SpawnActor<ACharacter>(Row->EnemyClass, &SpawnTransform, SpawnParams);
    }
}
```

---

## Common Hallucinations

### 1. BlueprintCallable on Properties

❌ **HALLUCINATION:**
```cpp
UPROPERTY(BlueprintCallable)  // WRONG: BlueprintCallable is for UFUNCTION
float Health;
```

✅ **CORRECT:**
```cpp
UPROPERTY(BlueprintReadWrite)
float Health;
```

### 2. BlueprintReadWrite on Functions

❌ **HALLUCINATION:**
```cpp
UFUNCTION(BlueprintReadWrite)  // WRONG: BlueprintReadWrite is for UPROPERTY
void SetHealth(float NewHealth);
```

✅ **CORRECT:**
```cpp
UFUNCTION(BlueprintCallable)
void SetHealth(float NewHealth);
```

### 3. BlueprintNativeEvent Without _Implementation

❌ **HALLUCINATION:** Implementing the function without the `_Implementation` suffix.

**Reality:** The function name without suffix is the thunk (dispatcher). The actual C++ body must use `_Implementation`.

### 4. Exposing Non-USTRUCT Types to Blueprint

❌ **HALLUCINATION:**
```cpp
// WRONG: Regular struct not exposed to reflection
struct FMyData
{
    float Value;
};

UPROPERTY(BlueprintReadWrite)
FMyData Data;  // COMPILE ERROR: not a USTRUCT
```

✅ **CORRECT:**
```cpp
USTRUCT(BlueprintType)
struct FMyData
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    float Value;
};

UPROPERTY(BlueprintReadWrite, Category = "Data")
FMyData Data;
```

### 5. Missing Category

❌ **HALLUCINATION:** Omitting Category causes functions/properties to appear uncategorized in Blueprint.

✅ **CORRECT:** Always include `Category = "CategoryName"` for organized Blueprint graphs.

### 6. TArray of Non-Blueprint Types

❌ **HALLUCINATION:**
```cpp
// WRONG: int is not a Blueprint-compatible type
UPROPERTY(BlueprintReadWrite)
TArray<int> Scores;
```

✅ **CORRECT:**
```cpp
// Use Unreal types for Blueprint compatibility
UPROPERTY(BlueprintReadWrite, Category = "Scores")
TArray<int32> Scores;
```

---

## Verification Checklist

### Before Exposing C++ to Blueprints

```
[ ] Does the class have MODULENAME_API export macro?
[ ] Is UCLASS using Blueprintable and/or BlueprintType as needed?
[ ] Do all Blueprint-exposed properties have Category specified?
[ ] Are Edit specifiers paired with Blueprint access specifiers?
[ ] Are BlueprintPure functions const with no side effects?
[ ] Do BlueprintNativeEvent functions have _Implementation suffix on body?
[ ] Do BlueprintImplementableEvent functions have NO C++ body?
[ ] Are Blueprint-exposed delegates using DYNAMIC delegate macros?
[ ] Are struct types used in UPROPERTY declared as USTRUCT(BlueprintType)?
[ ] Are enum types used in UPROPERTY declared as UENUM(BlueprintType)?
[ ] Do static library functions use WorldContext meta when needing world access?
[ ] Are all types Blueprint-compatible (int32 not int, FString not std::string)?
[ ] Is meta=(AllowPrivateAccess="true") used for private Blueprint properties?
```

---

## References

- [Exposing Gameplay Elements to Blueprints](https://dev.epicgames.com/documentation/en-us/unreal-engine/exposing-gameplay-elements-to-blueprints-in-unreal-engine)
- [Blueprint Function Libraries](https://dev.epicgames.com/documentation/en-us/unreal-engine/blueprint-function-libraries-in-unreal-engine)
- [UPROPERTY Specifiers](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-uproperty-specifiers)
- [UFUNCTION Specifiers](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-ufunction-specifiers)

---

*This guide must be consulted when exposing C++ code to Blueprints.*
