# Unreal Engine Macro Reference & LLM Hallucination Guide

A comprehensive guide to Unreal Engine's reflection system macros, common LLM hallucinations, and where to find accurate documentation.

---

## Table of Contents

1. [Overview](#overview)
2. [Core Macros](#core-macros)
3. [Common LLM Hallucinations](#common-llm-hallucinations)
4. [Where to Find Documentation](#where-to-find-documentation)
5. [Verification Strategies](#verification-strategies)

---

## Overview

Unreal Engine uses a **reflection system** powered by the **Unreal Header Tool (UHT)**. This system allows C++ code to be exposed to Blueprints, the editor, serialization, garbage collection, and other engine systems.

### How It Works

1. You tag classes, properties, and functions with macros like `UCLASS()`, `UPROPERTY()`, `UFUNCTION()`
2. The Unreal Header Tool (UHT) parses your header files before compilation
3. UHT generates additional C++ code (`.generated.h` files) with reflection metadata
4. The `GENERATED_BODY()` macro includes this generated code in your class

**Important:** These macros are **preprocessor directives** that UHT uses to generate code. They're not standard C++ macros.

---

## Core Macros

### **UCLASS()**

Marks a class for Unreal's reflection system and garbage collection.

**Syntax:**
```cpp
UCLASS([specifier1, specifier2, ...])
class MODULENAME_API UMyClass : public UObject
{
    GENERATED_BODY()
};
```

**Common Specifiers:**
- `Blueprintable` - Can be used as a Blueprint base class
- `BlueprintType` - Can be used as a variable type in Blueprints
- `Abstract` - Cannot be instantiated
- `NotBlueprintable` - Cannot be used in Blueprints
- `Config=ConfigName` - Can save properties to config files

---

### **GENERATED_BODY()**

Includes all generated reflection code for the class. Must be placed at the beginning of the class body.

```cpp
UCLASS()
class UMyClass : public UObject
{
    GENERATED_BODY()
    
public:
    UMyClass();
};
```

---

### **GENERATED_UCLASS_BODY()** (Legacy)

Older version that forces constructor signature: `ClassName(const FObjectInitializer& ObjectInitializer)`. Use `GENERATED_BODY()` for new code.

---

### **UPROPERTY()**

Exposes a class member variable to the reflection system.

**Common Specifiers:**
- `EditAnywhere` - Editable in editor and instances
- `EditDefaultsOnly` - Editable only in Blueprint defaults
- `EditInstanceOnly` - Editable only on instances
- `VisibleAnywhere` - Visible but not editable
- `BlueprintReadOnly` - Readable in Blueprints
- `BlueprintReadWrite` - Readable and writable in Blueprints
- `Replicated` - Replicated to clients
- `ReplicatedUsing=FunctionName` - Replicated with callback
- `SaveGame` - Saved in save game files
- `Category="Name"` - Groups properties in editor

```cpp
UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Stats")
float Health;
```

---

### **UFUNCTION()**

Exposes a class member function to the reflection system.

**Common Specifiers:**
- `BlueprintCallable` - Can be called from Blueprints
- `BlueprintPure` - Pure function (no side effects)
- `BlueprintImplementableEvent` - Implemented in Blueprint
- `BlueprintNativeEvent` - Can be overridden in Blueprint
- `Server` - Executed on server
- `Client` - Executed on client
- `NetMulticast` - Executed on server and all clients
- `Reliable` / `Unreliable` - Network delivery guarantee
- `Exec` - Can be executed from console

```cpp
UFUNCTION(BlueprintCallable, Category="Combat")
void TakeDamage(float DamageAmount);

UFUNCTION(BlueprintPure)
float GetHealthPercent() const;
```

---

### **USTRUCT()**

Marks a struct for reflection (not garbage collected like UObject).

```cpp
USTRUCT(BlueprintType)
struct FPlayerStats
{
    GENERATED_BODY()
    
    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    float Health;
    
    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    float Stamina;
};
```

---

### **UENUM()**

Marks an enum for reflection.

```cpp
UENUM(BlueprintType)
enum class EWeaponType : uint8
{
    Sword    UMETA(DisplayName="Sword"),
    Axe      UMETA(DisplayName="Axe"),
    Bow      UMETA(DisplayName="Bow")
};
```

---

### **UINTERFACE()**

Declares an interface that can be implemented by UObject classes.

```cpp
UINTERFACE(MinimalAPI, Blueprintable)
class UInteractable : public UInterface
{
    GENERATED_BODY()
};

class IInteractable
{
    GENERATED_BODY()
    
public:
    UFUNCTION(BlueprintCallable, BlueprintNativeEvent)
    void Interact(AActor* Instigator);
};
```

---

### **Delegate Macros**

Declare delegates (function pointers) for callbacks and events.

**Single-cast:**
```cpp
DECLARE_DELEGATE(FMyDelegate)
DECLARE_DELEGATE_OneParam(FMyDelegateOneParam, int32)
```

**Multi-cast:**
```cpp
DECLARE_MULTICAST_DELEGATE(FMyMulticastDelegate)
```

**Dynamic (Blueprint-compatible):**
```cpp
DECLARE_DYNAMIC_DELEGATE(FMyDynamicDelegate)
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnHealthChanged, float, NewHealth)
```

---

## Common LLM Hallucinations

### **1. Specifier Salad (Incompatible Combinations)**

**The Problem:** LLMs often combine valid specifiers in ways that violate C++ encapsulation rules or UHT requirements.

#### **Private Variables with Blueprint Access**

❌ **HALLUCINATION:**
```cpp
UCLASS()
class UMyClass : public UObject
{
    GENERATED_BODY()
    
private:
    // ERROR: Private variable with BlueprintReadWrite
    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    float Health;
};
```

**Why it fails:** UHT enforces C++ encapsulation. Private members cannot be accessed from Blueprints without explicit permission.

✅ **CORRECT OPTIONS:**

**Option 1: Make it public/protected**
```cpp
public:
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Stats")
    float Health;
```

**Option 2: Use AllowPrivateAccess meta tag**
```cpp
private:
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Stats", meta=(AllowPrivateAccess="true"))
    float Health;
```

**Option 3: Provide public getter/setter**
```cpp
private:
    UPROPERTY(Replicated)
    float Health;
    
public:
    UFUNCTION(BlueprintCallable, Category="Stats")
    float GetHealth() const { return Health; }
    
    UFUNCTION(BlueprintCallable, Category="Stats")
    void SetHealth(float NewHealth) { Health = NewHealth; }
```

#### **EditAnywhere without BlueprintReadWrite**

❌ **COMMON MISTAKE:**
```cpp
// Variable is editable in editor but not accessible in Blueprints
UPROPERTY(EditAnywhere, Category="Stats")
float Health;
```

**Impact:** The variable appears in the editor but cannot be read or written in Blueprint graphs.

✅ **CORRECT:**
```cpp
// Editable AND accessible in Blueprints
UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Stats")
float Health;
```

#### **Replication without GetLifetimeReplicatedProps**

❌ **INCOMPLETE:**
```cpp
UCLASS()
class AMyActor : public AActor
{
    GENERATED_BODY()
    
    UPROPERTY(Replicated)
    float Health;
    // Missing: GetLifetimeReplicatedProps implementation
};
```

✅ **CORRECT:**
```cpp
// Header
UCLASS()
class AMyActor : public AActor
{
    GENERATED_BODY()
    
    UPROPERTY(Replicated)
    float Health;
    
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};

// Source
#include "Net/UnrealNetwork.h"

void AMyActor::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    
    DOREPLIFETIME(AMyActor, Health);
}
```

#### **BlueprintPure with Non-Const Functions**

❌ **HALLUCINATION:**
```cpp
// BlueprintPure should be const and have no side effects
UFUNCTION(BlueprintPure)
void ModifyHealth(float Amount)  // Not const, has side effects
{
    Health += Amount;
}
```

✅ **CORRECT:**
```cpp
// Pure function: const, no side effects
UFUNCTION(BlueprintPure, Category="Stats")
float GetHealthPercent() const
{
    return Health / MaxHealth;
}

// Non-pure function for modifications
UFUNCTION(BlueprintCallable, Category="Stats")
void ModifyHealth(float Amount)
{
    Health += Amount;
}
```

---

### **2. Fake Specifiers (Non-Existent)**

**The Problem:** LLMs invent specifiers that sound logical but don't exist in Unreal Engine.

#### **Networking Hallucinations**

❌ **HALLUCINATIONS:**
```cpp
// "NetworkSynced" does not exist
UPROPERTY(ReplicatedUsing=OnRep_Health, NetworkSynced)
float Health;

// "Networked" does not exist
UPROPERTY(Networked)
float Mana;

// "Net" does not exist
UPROPERTY(Net)
float Stamina;

// "Synchronized" does not exist
UPROPERTY(Synchronized)
float Score;
```

✅ **CORRECT:**
```cpp
// Use "Replicated" for basic replication
UPROPERTY(Replicated)
float Health;

// Use "ReplicatedUsing" for replication with callback
UPROPERTY(ReplicatedUsing=OnRep_Health)
float Health;

UFUNCTION()
void OnRep_Health();
```

#### **Blueprint Hallucinations**

❌ **HALLUCINATIONS:**
```cpp
// "BlueprintVisible" does not exist
UPROPERTY(BlueprintVisible)
float Health;

// "Callable" does not exist
UFUNCTION(Callable)
void MyFunction();

// "Pure" does not exist
UFUNCTION(Pure)
float GetValue();

// "Event" does not exist
UFUNCTION(Event)
void OnDamaged();
```

✅ **CORRECT:**
```cpp
// Use "VisibleAnywhere" or "VisibleDefaultsOnly"
UPROPERTY(VisibleAnywhere)
float Health;

// Use "BlueprintCallable"
UFUNCTION(BlueprintCallable)
void MyFunction();

// Use "BlueprintPure"
UFUNCTION(BlueprintPure)
float GetValue() const;

// Use "BlueprintImplementableEvent" or "BlueprintNativeEvent"
UFUNCTION(BlueprintNativeEvent)
void OnDamaged();
```

#### **Editor Hallucinations**

❌ **HALLUCINATIONS:**
```cpp
// "Editable" does not exist
UPROPERTY(Editable)
float Health;

// "Readonly" does not exist
UPROPERTY(Readonly)
float MaxHealth;

// "Serializable" does not exist (serialization is default)
UPROPERTY(Serializable)
float Score;
```

✅ **CORRECT:**
```cpp
// Use specific Edit specifiers
UPROPERTY(EditAnywhere)
float Health;

// Use BlueprintReadOnly for read-only Blueprint access
UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
float MaxHealth;

// Properties are serializable by default
UPROPERTY()
float Score;

// Use Transient to PREVENT serialization
UPROPERTY(Transient)
float TemporaryValue;
```

---

### **3. Delegate Macro Confusion**

**The Problem:** LLMs confuse different delegate types and mix up their syntax, especially for Blueprint-compatible delegates.

#### **Understanding Delegate Types**

| Delegate Type | Blueprint Compatible | Multi-Cast | Use Case |
|--------------|---------------------|------------|----------|
| `DECLARE_DELEGATE` | ❌ No | ❌ No | C++-only callbacks |
| `DECLARE_MULTICAST_DELEGATE` | ❌ No | ✅ Yes | C++-only events |
| `DECLARE_DYNAMIC_DELEGATE` | ✅ Yes | ❌ No | Blueprint callbacks |
| `DECLARE_DYNAMIC_MULTICAST_DELEGATE` | ✅ Yes | ✅ Yes | Blueprint events |
| `DECLARE_EVENT` | ❌ No | ✅ Yes | C++-only restricted events |

#### **Common Delegate Hallucinations**

❌ **HALLUCINATION 1: Wrong macro for Blueprint delegates**
```cpp
// WRONG: DECLARE_EVENT cannot be exposed to Blueprints
DECLARE_EVENT(AMyActor, FOnHealthChanged)

UCLASS()
class AMyActor : public AActor
{
    GENERATED_BODY()
    
public:
    // ERROR: Cannot use BlueprintAssignable with non-dynamic delegate
    UPROPERTY(BlueprintAssignable)
    FOnHealthChanged OnHealthChanged;
};
```

✅ **CORRECT:**
```cpp
// Use DECLARE_DYNAMIC_MULTICAST_DELEGATE for Blueprint events
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnHealthChanged, float, NewHealth);

UCLASS()
class AMyActor : public AActor
{
    GENERATED_BODY()
    
public:
    UPROPERTY(BlueprintAssignable, Category="Events")
    FOnHealthChanged OnHealthChanged;
};
```

❌ **HALLUCINATION 2: Wrong parameter syntax**
```cpp
// WRONG: Missing parameter name
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnDamaged, float, AActor*);

// WRONG: Wrong order (type, name, type, name...)
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnDamaged, DamageAmount, float, Instigator, AActor*);
```

✅ **CORRECT:**
```cpp
// Correct: Type, Name, Type, Name...
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnDamaged, float, DamageAmount, AActor*, Instigator);
```

❌ **HALLUCINATION 3: Confusing delegate types**
```cpp
// WRONG: Using multicast delegate for single binding
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnInteract);

UCLASS()
class UMyComponent : public UActorComponent
{
    GENERATED_BODY()
    
public:
    // Only one listener needed, but using multicast
    UPROPERTY(BlueprintAssignable)
    FOnInteract OnInteract;
    
    void Interact()
    {
        // Inefficient for single listener
        OnInteract.Broadcast();
    }
};
```

✅ **CORRECT (if only one listener needed):**
```cpp
// Use single-cast delegate for one listener
DECLARE_DYNAMIC_DELEGATE(FOnInteract);

UCLASS()
class UMyComponent : public UActorComponent
{
    GENERATED_BODY()
    
public:
    // Single listener
    UPROPERTY(BlueprintAssignable)
    FOnInteract OnInteract;
    
    void Interact()
    {
        // Execute single delegate
        OnInteract.ExecuteIfBound();
    }
};
```

#### **Delegate Macro Reference**

**No Parameters:**
```cpp
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FMyDelegate);
```

**One Parameter:**
```cpp
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FMyDelegate, float, Value);
```

**Two Parameters:**
```cpp
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FMyDelegate, float, Value1, int32, Value2);
```

**Three Parameters:**
```cpp
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FMyDelegate, float, Value1, int32, Value2, FString, Value3);
```

**Pattern:** Always `Type, Name, Type, Name...`

#### **Complete Delegate Example**

```cpp
// Header file
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnHealthChanged, float, NewHealth, float, OldHealth);

UCLASS()
class MYGAME_API AMyCharacter : public ACharacter
{
    GENERATED_BODY()
    
private:
    UPROPERTY(ReplicatedUsing=OnRep_Health)
    float Health;
    
    float PreviousHealth;
    
public:
    // Blueprint-assignable event
    UPROPERTY(BlueprintAssignable, Category="Events")
    FOnHealthChanged OnHealthChanged;
    
    UFUNCTION()
    void OnRep_Health();
    
    UFUNCTION(BlueprintCallable, Category="Stats")
    void SetHealth(float NewHealth);
    
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};

// Source file
#include "Net/UnrealNetwork.h"

void AMyCharacter::OnRep_Health()
{
    // Broadcast to all listeners (Blueprint and C++)
    OnHealthChanged.Broadcast(Health, PreviousHealth);
}

void AMyCharacter::SetHealth(float NewHealth)
{
    PreviousHealth = Health;
    Health = NewHealth;
    
    // Broadcast event
    OnHealthChanged.Broadcast(Health, PreviousHealth);
}

void AMyCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AMyCharacter, Health);
}
```

---

### **4. Non-Existent Macros**

❌ **HALLUCINATIONS:**
- `UCLASS_BODY()` - Doesn't exist
- `UPROPERTY_BODY()` - Doesn't exist
- `UFUNCTION_BODY()` - Doesn't exist
- `UDELEGATE()` - Doesn't exist
- `UMACRO()` - Doesn't exist
- `UEVENT()` - Doesn't exist (use `DECLARE_EVENT`)
- `UCOMPONENT()` - Doesn't exist
- `GENERATED_CLASS_BODY()` - Doesn't exist

✅ **CORRECT:**
- `GENERATED_BODY()`
- `GENERATED_UCLASS_BODY()` (legacy)
- `DECLARE_DYNAMIC_DELEGATE()`

---

### **5. Invalid UPROPERTY Specifiers**

❌ **HALLUCINATIONS:**
- `UPROPERTY(Editable)` - Use `EditAnywhere`, `EditDefaultsOnly`, etc.
- `UPROPERTY(Public)` - Use C++ access specifiers
- `UPROPERTY(Serializable)` - Serialization is default
- `UPROPERTY(BlueprintVisible)` - Use `VisibleAnywhere`
- `UPROPERTY(Readonly)` - Use `BlueprintReadOnly`
- `UPROPERTY(Replicate)` - Use `Replicated`
- `UPROPERTY(Net)` - Use `Replicated`

✅ **CORRECT:**
```cpp
UPROPERTY(EditAnywhere)
UPROPERTY(VisibleAnywhere)
UPROPERTY(BlueprintReadOnly)
UPROPERTY(Replicated)
```

---

### **6. Invalid UFUNCTION Specifiers**

❌ **HALLUCINATIONS:**
- `UFUNCTION(Public)` - Use C++ access specifiers
- `UFUNCTION(Virtual)` - Use C++ `virtual` keyword
- `UFUNCTION(Callable)` - Use `BlueprintCallable`
- `UFUNCTION(Pure)` - Use `BlueprintPure`
- `UFUNCTION(Event)` - Use `BlueprintImplementableEvent`
- `UFUNCTION(RPC)` - Use `Server`, `Client`, or `NetMulticast`

✅ **CORRECT:**
```cpp
UFUNCTION(BlueprintCallable)
UFUNCTION(BlueprintPure)
UFUNCTION(Server, Reliable)
```

---

### **7. Invalid UCLASS Specifiers**

❌ **HALLUCINATIONS:**
- `UCLASS(Blueprintable=true)` - No `=true` needed
- `UCLASS(Public)` - Not a valid specifier
- `UCLASS(Component)` - Inherit from `UActorComponent`

✅ **CORRECT:**
```cpp
UCLASS(Blueprintable)
UCLASS(Abstract)
UCLASS(Config=Game)
```

---

### **8. Incorrect Syntax**

❌ **HALLUCINATIONS:**
```cpp
// Missing parentheses
UCLASS
class UMyClass : public UObject {};

// Wrong placement
class UMyClass : public UObject
{
    UCLASS()  // Wrong - goes before class
};

// Missing semicolon
UCLASS()
class UMyClass : public UObject
{
    GENERATED_BODY()  // Missing semicolon after this
};

// Using both macros
GENERATED_BODY()
GENERATED_UCLASS_BODY()  // Wrong - use only one
```

✅ **CORRECT:**
```cpp
UCLASS()
class UMyClass : public UObject
{
    GENERATED_BODY()
    
public:
    UMyClass();
};
```

---

### **9. Misapplied Macros**

❌ **HALLUCINATIONS:**
```cpp
// UPROPERTY on local variables
void MyFunction()
{
    UPROPERTY(EditAnywhere)  // Wrong
    float LocalVar;
}

// BlueprintCallable on properties
UPROPERTY(BlueprintCallable)  // Wrong
float MyValue;

// Smart pointers with UObjects
UPROPERTY()
TSharedPtr<UMyObject> MyObject;  // Wrong

// Reflection on non-UObject classes
class FMyClass
{
    GENERATED_BODY()  // Wrong
};
```

✅ **CORRECT:**
```cpp
// UPROPERTY on class members
UCLASS()
class UMyClass : public UObject
{
    GENERATED_BODY()
    
    UPROPERTY(EditAnywhere)
    float MyValue;
};

// BlueprintCallable on functions
UFUNCTION(BlueprintCallable)
void MyFunction();

// Raw pointers for UObjects
UPROPERTY()
UMyObject* MyObject;

// USTRUCT for non-UObject structs
USTRUCT(BlueprintType)
struct FMyStruct
{
    GENERATED_BODY()
};
```

---

### **10. Metadata Confusion**

❌ **HALLUCINATIONS:**
```cpp
UPROPERTY(meta="DisplayName=My Value")  // Wrong syntax
UFUNCTION(ToolTip="Text")  // Use meta=
UPROPERTY(DisplayName="Value")  // Use meta=
```

✅ **CORRECT:**
```cpp
UPROPERTY(EditAnywhere, meta=(DisplayName="My Value", ToolTip="Tooltip text"))
float MyValue;
```

---

## Where to Find Documentation

### **Official Unreal Engine Documentation**

**Primary Hub:**
- https://dev.epicgames.com/documentation/en-us/unreal-engine/

**Key Pages:**
1. **Reflection System:** Search for "Reflection System in Unreal Engine"
2. **Objects:** Search for "Objects in Unreal Engine"
3. **Metadata Specifiers:** Search for "Metadata Specifiers"
4. **UPROPERTY Specifiers:** Search for "UPROPERTY Specifiers"
5. **UFUNCTION Specifiers:** Search for "UFUNCTION Specifiers"
6. **UCLASS Specifiers:** Search for "UCLASS Specifiers"

**Navigation Tips:**
- Select your UE version from dropdown (5.0, 5.1, 5.2, 5.3, 5.4, etc.)
- Use search bar for specific topics
- Browse categories in left sidebar

---

### **Unreal Engine Source Code**

**GitHub Repository:**
- https://github.com/EpicGames/UnrealEngine
- Requires Epic Games account linked to GitHub
- Setup: https://www.unrealengine.com/en-US/ue-on-github

**Key Source Files:**
1. **ObjectMacros.h** - `Engine/Source/Runtime/CoreUObject/Public/UObject/ObjectMacros.h`
   - Contains UCLASS, UPROPERTY, UFUNCTION definitions
2. **Class.h** - `Engine/Source/Runtime/CoreUObject/Public/UObject/Class.h`
   - UClass implementation
3. **ScriptMacros.h** - `Engine/Source/Runtime/CoreUObject/Public/UObject/ScriptMacros.h`
   - Delegate macros

---

### **Community Resources**

1. **Unreal Engine Forums:** https://forums.unrealengine.com/
2. **Unreal Slackers Discord:** Large developer community
3. **Stack Overflow:** Tags `unreal-engine4`, `unreal-engine5`
4. **Unreal Community Wiki:** https://unrealcommunity.wiki/
5. **YouTube:** Unreal Engine Official channel

---

## Verification Strategies

### **1. Check Official Documentation**
Always verify macros and specifiers in the official Unreal Engine documentation first.

### **2. Use IDE Autocomplete**
Your IDE knows valid specifiers - use Ctrl+Space to see options:
```cpp
UPROPERTY(Edit  // Press Ctrl+Space
```

### **3. Test Compile**
Invalid specifiers will cause compilation errors. The Unreal Header Tool will report unknown specifiers.

### **4. Search Engine Source**
When in doubt, search the Unreal Engine source code on GitHub for examples.

### **5. Check Generated Code**
Look at `.generated.h` files to understand what UHT creates from your macros.

### **6. Use Version-Specific Documentation**
Always check documentation for your specific Unreal Engine version - specifiers can change between versions.

---

## Best Practices

1. **Use GENERATED_BODY()** instead of legacy `GENERATED_UCLASS_BODY()`
2. **Be specific with Edit specifiers** - Use `EditDefaultsOnly` vs `EditAnywhere` appropriately
3. **Use BlueprintPure for getters** - Cleaner Blueprint graphs
4. **Organize with Categories** - `Category="Stats|Health"`
5. **Never use reflection macros with UObject smart pointers** - Use raw pointers
6. **Forward declare when possible** - Reduces compile times
7. **Implement replication correctly** - Override `GetLifetimeReplicatedProps()`

---

## Quick Reference

### Valid UPROPERTY Specifiers
- Edit: `EditAnywhere`, `EditDefaultsOnly`, `EditInstanceOnly`
- Visible: `VisibleAnywhere`, `VisibleDefaultsOnly`, `VisibleInstanceOnly`
- Blueprint: `BlueprintReadOnly`, `BlueprintReadWrite`, `BlueprintAssignable`
- Network: `Replicated`, `ReplicatedUsing=Function`
- Save: `SaveGame`, `Transient`
- Config: `Config`, `GlobalConfig`

### Valid UFUNCTION Specifiers
- Blueprint: `BlueprintCallable`, `BlueprintPure`, `BlueprintImplementableEvent`, `BlueprintNativeEvent`
- Network: `Server`, `Client`, `NetMulticast`, `Reliable`, `Unreliable`
- Other: `Exec`, `CallInEditor`, `Category="Name"`

### Valid UCLASS Specifiers
- Blueprint: `Blueprintable`, `BlueprintType`, `NotBlueprintable`
- Instancing: `Abstract`, `NotPlaceable`, `Placeable`
- Config: `Config=Name`, `DefaultConfig`
- Other: `Transient`, `MinimalAPI`

---

## References

- **Official Documentation:** https://dev.epicgames.com/documentation/
- **Source Code:** https://github.com/EpicGames/UnrealEngine
- **Forums:** https://forums.unrealengine.com/
- **Community Wiki:** https://unrealcommunity.wiki/

---

*Last Updated: November 2024*
*For Unreal Engine 5.x*
