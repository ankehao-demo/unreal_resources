# Unreal Engine Networking Patterns Guide

A comprehensive reference for replication, RPCs, authority, ownership, and multiplayer networking patterns. Designed for LLM hallucination prevention.

---

## Table of Contents

1. [Network Architecture](#network-architecture)
2. [Property Replication](#property-replication)
3. [Remote Procedure Calls (RPCs)](#remote-procedure-calls-rpcs)
4. [Authority and Ownership](#authority-and-ownership)
5. [Network Relevancy](#network-relevancy)
6. [Common Hallucinations](#common-hallucinations)
7. [Complete Networking Example](#complete-networking-example)
8. [Verification Checklist](#verification-checklist)

---

## Network Architecture

### Server-Authoritative Model

Unreal Engine uses a **listen-server or dedicated-server** model where the server is the authority for gameplay state.

```
Server (Authority)
├── Owns all GameMode logic
├── Has authority over all replicated actors
├── Validates client requests
└── Replicates state to clients

Client 1 (Autonomous Proxy for local player)
├── Sends input to server via RPCs
├── Receives replicated state
├── Runs prediction for responsiveness
└── Has autonomous proxy of own Pawn

Client 2 (Simulated Proxy for remote players)
├── Sees replicated state from server
├── Remote pawns are simulated proxies
└── No authority over any gameplay state
```

### Network Roles

| Role | Meaning | Access via |
|------|---------|-----------|
| `ROLE_Authority` | Server instance of the actor | `GetLocalRole() == ROLE_Authority` |
| `ROLE_AutonomousProxy` | Client's own controlled pawn | `GetLocalRole() == ROLE_AutonomousProxy` |
| `ROLE_SimulatedProxy` | Other clients' pawns on this machine | `GetLocalRole() == ROLE_SimulatedProxy` |
| `ROLE_None` | Not replicated | `GetLocalRole() == ROLE_None` |

### Checking Authority

❌ **WRONG: Using Role checks incorrectly**
```cpp
// WRONG: Comparing to wrong role
if (Role == ROLE_Authority)  // 'Role' is deprecated, use GetLocalRole()
{
    // Server logic
}
```

✅ **CORRECT: Modern authority checks**
```cpp
// Check if this is the server (authority)
if (HasAuthority())
{
    // This runs only on the server
}

// Check specific roles
if (GetLocalRole() == ROLE_AutonomousProxy)
{
    // This is the owning client's version
}

// Alternative: Check net mode
if (GetNetMode() == NM_DedicatedServer)
{
    // Dedicated server only
}
else if (GetNetMode() == NM_Client)
{
    // Client only
}
```

---

## Property Replication

### Basic Replication Setup

❌ **WRONG: Incomplete replication setup**
```cpp
UCLASS()
class AMyActor : public AActor
{
    GENERATED_BODY()

    UPROPERTY(Replicated)
    float Health;
    // MISSING: GetLifetimeReplicatedProps override
    // MISSING: bReplicates = true in constructor
};
```

✅ **CORRECT: Complete replication setup**
```cpp
// Header
UCLASS()
class MYGAME_API AMyActor : public AActor
{
    GENERATED_BODY()

public:
    AMyActor();

    UPROPERTY(ReplicatedUsing = OnRep_Health, BlueprintReadOnly, Category = "Stats")
    float Health;

    UFUNCTION()
    void OnRep_Health();

    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};

// Source
#include "Net/UnrealNetwork.h"

AMyActor::AMyActor()
{
    bReplicates = true;  // REQUIRED for any replication
    SetReplicateMovement(true);  // Optional: replicate transform
}

void AMyActor::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);

    DOREPLIFETIME(AMyActor, Health);
}

void AMyActor::OnRep_Health()
{
    // Called on clients when Health changes
    UpdateHealthUI();
}
```

### Conditional Replication

```cpp
void AMyActor::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);

    // Replicate to everyone
    DOREPLIFETIME(AMyActor, Health);

    // Replicate only to the owning client
    DOREPLIFETIME_CONDITION(AMyActor, Ammo, COND_OwnerOnly);

    // Replicate only on initial replication (spawn)
    DOREPLIFETIME_CONDITION(AMyActor, TeamID, COND_InitialOnly);

    // Skip owner (owner already knows their own input)
    DOREPLIFETIME_CONDITION(AMyActor, AimRotation, COND_SkipOwner);

    // Replicate only to simulated proxies (remote clients)
    DOREPLIFETIME_CONDITION(AMyActor, SimulatedData, COND_SimulatedOnly);

    // Replicate only to autonomous proxy (owning client)
    DOREPLIFETIME_CONDITION(AMyActor, AutonomousData, COND_AutonomousOnly);
}
```

### Replication Conditions Reference

| Condition | Replicates To | Use Case |
|-----------|--------------|----------|
| `COND_None` | Everyone (default) | Shared state like health, score |
| `COND_OwnerOnly` | Owning client only | Ammo, inventory, private data |
| `COND_SkipOwner` | Everyone except owner | Data owner already has locally |
| `COND_SimulatedOnly` | Simulated proxies | Visual state for remote players |
| `COND_AutonomousOnly` | Autonomous proxy | Data only local player needs |
| `COND_InitialOnly` | Once on spawn | Team ID, class, static properties |
| `COND_Custom` | Custom logic | Advanced conditional replication |

### OnRep Functions

❌ **WRONG: OnRep signature mistakes**
```cpp
// WRONG: OnRep function takes the NEW value
UFUNCTION()
void OnRep_Health(float NewHealth);  // WRONG parameter

// WRONG: OnRep not declared as UFUNCTION
void OnRep_Health();  // Missing UFUNCTION macro
```

✅ **CORRECT: OnRep patterns**
```cpp
// No-parameter version (most common)
UFUNCTION()
void OnRep_Health();

// With previous value (UE5 feature)
UFUNCTION()
void OnRep_Health(float OldHealth);  // Parameter is the OLD value, not new

// Implementation
void AMyActor::OnRep_Health(float OldHealth)
{
    // Health already contains the NEW value
    // OldHealth contains what it was before
    if (Health < OldHealth)
    {
        PlayDamageEffect();
    }
}
```

---

## Remote Procedure Calls (RPCs)

### RPC Types

| RPC Type | Executed On | Called From | Use Case |
|----------|-----------|-------------|----------|
| `Server` | Server | Client | Send input/requests to server |
| `Client` | Owning client | Server | Send data to specific client |
| `NetMulticast` | Server + all clients | Server | Broadcast events (explosions, sounds) |

### Server RPCs

❌ **WRONG: Server RPC without validation**
```cpp
// WRONG: No validation - clients can cheat
UFUNCTION(Server, Reliable)
void ServerSetHealth(float NewHealth);

void AMyCharacter::ServerSetHealth_Implementation(float NewHealth)
{
    Health = NewHealth;  // Client can set any value!
}
```

✅ **CORRECT: Server RPC with validation**
```cpp
// Header
UFUNCTION(Server, Reliable, WithValidation)
void ServerApplyDamage(float DamageAmount);

// Source
bool AMyCharacter::ServerApplyDamage_Validate(float DamageAmount)
{
    // Validate on server - return false disconnects the cheater
    return DamageAmount >= 0.0f && DamageAmount <= MaxDamagePerHit;
}

void AMyCharacter::ServerApplyDamage_Implementation(float DamageAmount)
{
    // Server-authoritative damage application
    Health = FMath::Clamp(Health - DamageAmount, 0.0f, MaxHealth);

    if (Health <= 0.0f)
    {
        Die();
    }
}
```

### Client RPCs

```cpp
// Header
UFUNCTION(Client, Reliable)
void ClientShowDamageNumber(float DamageAmount, FVector WorldLocation);

// Source
void AMyCharacter::ClientShowDamageNumber_Implementation(float DamageAmount, FVector WorldLocation)
{
    // Runs only on the owning client
    if (AMyHUD* HUD = Cast<AMyHUD>(GetWorld()->GetFirstPlayerController()->GetHUD()))
    {
        HUD->AddDamageNumber(DamageAmount, WorldLocation);
    }
}
```

### Multicast RPCs

```cpp
// Header
UFUNCTION(NetMulticast, Unreliable)
void MulticastPlayExplosionEffect(FVector Location, float Radius);

// Source
void AMyActor::MulticastPlayExplosionEffect_Implementation(FVector Location, float Radius)
{
    // Runs on server AND all clients
    UGameplayStatics::SpawnEmitterAtLocation(GetWorld(), ExplosionParticle, Location);
    UGameplayStatics::PlaySoundAtLocation(GetWorld(), ExplosionSound, Location);
}

// Called from server
void AMyActor::Explode()
{
    if (HasAuthority())
    {
        // Apply damage (server only)
        ApplyRadialDamage(Location, Radius);

        // Broadcast visual effect to all
        MulticastPlayExplosionEffect(Location, Radius);
    }
}
```

### Reliable vs Unreliable

| Type | Guarantee | Use Case |
|------|-----------|----------|
| `Reliable` | Guaranteed delivery, ordered | Game-critical: damage, death, pickup, state changes |
| `Unreliable` | May be dropped, unordered | Cosmetic: particles, sounds, non-critical animations |

❌ **WRONG: Everything Reliable**
```cpp
// WRONG: Cosmetic RPCs should be Unreliable
UFUNCTION(NetMulticast, Reliable)
void MulticastPlayFootstepSound();  // Wasteful - footsteps can be skipped

// WRONG: High-frequency RPCs as Reliable saturate bandwidth
UFUNCTION(Server, Reliable)
void ServerUpdateAimRotation(FRotator NewRotation);  // Called every frame!
```

✅ **CORRECT: Choose reliability appropriately**
```cpp
// Cosmetic: Unreliable (OK to miss occasionally)
UFUNCTION(NetMulticast, Unreliable)
void MulticastPlayFootstepSound();

// Critical: Reliable (must arrive)
UFUNCTION(Server, Reliable, WithValidation)
void ServerFireWeapon(FVector_NetQuantize AimLocation);

// High-frequency: Unreliable (bandwidth friendly)
UFUNCTION(Server, Unreliable)
void ServerUpdateAimRotation(FRotator NewRotation);
```

### RPC Naming Convention

All RPCs require `_Implementation` suffix for the actual function body:

```cpp
// Declaration
UFUNCTION(Server, Reliable)
void ServerDoSomething();

// Implementation (MUST have _Implementation suffix)
void AMyActor::ServerDoSomething_Implementation()
{
    // Actual logic here
}

// Validation (optional, requires WithValidation)
bool AMyActor::ServerDoSomething_Validate()
{
    return true;
}
```

---

## Authority and Ownership

### Actor Ownership

Ownership determines which client can call Server RPCs on an actor and which client receives `COND_OwnerOnly` replicated properties.

```cpp
// Set owner during spawn
FActorSpawnParameters SpawnParams;
SpawnParams.Owner = PlayerController;  // This PlayerController owns the spawned actor
AMyWeapon* Weapon = GetWorld()->SpawnActor<AMyWeapon>(WeaponClass, &Transform, SpawnParams);

// Set owner after spawn
Weapon->SetOwner(PlayerController);

// Check ownership
AActor* Owner = MyActor->GetOwner();
```

### Authority Patterns

❌ **WRONG: Running authority logic on clients**
```cpp
void AMyActor::TakeDamage(float Damage)
{
    // WRONG: Runs on all machines - health desyncs
    Health -= Damage;
    if (Health <= 0)
    {
        Destroy();
    }
}
```

✅ **CORRECT: Server-authoritative damage**
```cpp
void AMyActor::TakeDamage(float Damage)
{
    if (!HasAuthority())
    {
        return;  // Only server processes damage
    }

    Health = FMath::Max(Health - Damage, 0.0f);

    if (Health <= 0.0f)
    {
        MulticastOnDeath();  // Broadcast death to all clients
        Destroy();
    }
}
```

---

## Network Relevancy

### What is Relevancy?

Actors are only replicated to clients for whom they are "relevant." By default, relevancy is distance-based.

```cpp
// Configure relevancy in constructor
AMyActor::AMyActor()
{
    bReplicates = true;
    bAlwaysRelevant = false;  // Default: distance-based
    NetCullDistanceSquared = 225000000.0f;  // ~15000 units

    // Always relevant (use sparingly - affects bandwidth)
    // bAlwaysRelevant = true;  // GameState, managers
}

// Custom relevancy
bool AMyActor::IsNetRelevantFor(const AActor* RealViewer, const AActor* ViewTarget,
    const FVector& SrcLocation) const
{
    // Custom relevancy logic
    if (bAlwaysRelevant)
    {
        return true;
    }

    return Super::IsNetRelevantFor(RealViewer, ViewTarget, SrcLocation);
}
```

---

## Common Hallucinations

### 1. Missing bReplicates

❌ **HALLUCINATION:** Adding `Replicated` properties without enabling replication on the actor.

**Fix:** Always set `bReplicates = true` in the constructor.

### 2. Missing GetLifetimeReplicatedProps

❌ **HALLUCINATION:** Using `UPROPERTY(Replicated)` without overriding `GetLifetimeReplicatedProps`.

**Fix:** Always override and call `DOREPLIFETIME` for every replicated property.

### 3. Missing _Implementation Suffix

❌ **HALLUCINATION:** Writing RPC body without `_Implementation` suffix.
```cpp
void AMyActor::ServerFire()  // WRONG: Needs _Implementation
{
    // This compiles but never executes as the RPC body
}
```

### 4. Calling Server RPCs from Server

❌ **HALLUCINATION:** Server calling its own Server RPC directly.
```cpp
// On Server
ServerDoSomething();  // This works, but it's unnecessary overhead
```

✅ **CORRECT:**
```cpp
if (HasAuthority())
{
    ServerDoSomething_Implementation();  // Call implementation directly on server
}
else
{
    ServerDoSomething();  // Client sends RPC to server
}
```

### 5. Multicast from Client

❌ **HALLUCINATION:** Calling NetMulticast RPCs from client code.

**Reality:** `NetMulticast` RPCs should only be called on the server. If called from a client, they only execute locally.

### 6. Replicated Subobject Confusion

❌ **HALLUCINATION:** Assuming components replicate automatically.

**Reality:** Actor components need explicit replication setup:
```cpp
AMyActor::AMyActor()
{
    bReplicates = true;

    InventoryComponent = CreateDefaultSubobject<UInventoryComponent>(TEXT("Inventory"));
    InventoryComponent->SetIsReplicatedByDefault(true);  // REQUIRED
}
```

### 7. OnRep Parameter Confusion

❌ **HALLUCINATION:** Thinking the OnRep parameter is the new value.

**Reality:** The optional parameter is the **old/previous** value. The member variable already contains the new value.

---

## Complete Networking Example

### Networked Health System

```cpp
// Header: MyCharacter.h
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "MyCharacter.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnHealthChanged, float, NewHealth, float, MaxHealth);

UCLASS()
class MYGAME_API AMyCharacter : public ACharacter
{
    GENERATED_BODY()

public:
    AMyCharacter();

    UPROPERTY(ReplicatedUsing = OnRep_Health, BlueprintReadOnly, Category = "Stats")
    float Health;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Stats")
    float MaxHealth;

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnHealthChanged OnHealthChanged;

    UFUNCTION(BlueprintCallable, Category = "Combat")
    void ApplyDamage(float DamageAmount, AActor* DamageCauser);

    UFUNCTION(Server, Reliable, WithValidation)
    void ServerApplyDamage(float DamageAmount, AActor* DamageCauser);

    UFUNCTION(NetMulticast, Unreliable)
    void MulticastPlayHitReaction();

    UFUNCTION(Client, Reliable)
    void ClientNotifyDeath(AActor* Killer);

    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
    UFUNCTION()
    void OnRep_Health(float OldHealth);

    void Die(AActor* Killer);
};

// Source: MyCharacter.cpp
#include "MyCharacter.h"
#include "Net/UnrealNetwork.h"

AMyCharacter::AMyCharacter()
{
    bReplicates = true;
    MaxHealth = 100.0f;
    Health = MaxHealth;
}

void AMyCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AMyCharacter, Health);
}

void AMyCharacter::ApplyDamage(float DamageAmount, AActor* DamageCauser)
{
    if (HasAuthority())
    {
        // Server: apply directly
        ServerApplyDamage_Implementation(DamageAmount, DamageCauser);
    }
    else
    {
        // Client: send to server
        ServerApplyDamage(DamageAmount, DamageCauser);
    }
}

bool AMyCharacter::ServerApplyDamage_Validate(float DamageAmount, AActor* DamageCauser)
{
    return DamageAmount >= 0.0f && DamageAmount <= 10000.0f;
}

void AMyCharacter::ServerApplyDamage_Implementation(float DamageAmount, AActor* DamageCauser)
{
    if (Health <= 0.0f)
    {
        return;  // Already dead
    }

    float OldHealth = Health;
    Health = FMath::Clamp(Health - DamageAmount, 0.0f, MaxHealth);

    OnHealthChanged.Broadcast(Health, MaxHealth);
    MulticastPlayHitReaction();

    if (Health <= 0.0f)
    {
        Die(DamageCauser);
    }
}

void AMyCharacter::OnRep_Health(float OldHealth)
{
    OnHealthChanged.Broadcast(Health, MaxHealth);

    if (Health < OldHealth)
    {
        // Visual damage feedback on client
    }
}

void AMyCharacter::MulticastPlayHitReaction_Implementation()
{
    // Play hit animation, sound, particles on all machines
}

void AMyCharacter::ClientNotifyDeath_Implementation(AActor* Killer)
{
    // Show death screen on owning client
}

void AMyCharacter::Die(AActor* Killer)
{
    if (!HasAuthority())
    {
        return;
    }

    // Notify the owning client
    ClientNotifyDeath(Killer);

    // Broadcast death effects
    // MulticastPlayDeathEffect();
}
```

---

## Verification Checklist

### Before Generating Networking Code

```
[ ] Is bReplicates = true set in the constructor?
[ ] Does every UPROPERTY(Replicated) have a DOREPLIFETIME entry?
[ ] Is GetLifetimeReplicatedProps overridden and calling Super?
[ ] Is #include "Net/UnrealNetwork.h" in the .cpp file?
[ ] Do all RPCs have _Implementation suffix on the function body?
[ ] Do Server RPCs have WithValidation where appropriate?
[ ] Is Reliable used only for critical RPCs (not cosmetic)?
[ ] Are authority checks (HasAuthority()) guarding server logic?
[ ] Is the OnRep parameter the OLD value (not new)?
[ ] Are NetMulticast RPCs only called from server code?
[ ] Does the actor have proper ownership for COND_OwnerOnly properties?
[ ] Are replicated components calling SetIsReplicatedByDefault(true)?
```

---

## References

- [Networking and Multiplayer in Unreal Engine](https://dev.epicgames.com/documentation/en-us/unreal-engine/networking-and-multiplayer-in-unreal-engine)
- [Property Replication](https://dev.epicgames.com/documentation/en-us/unreal-engine/replicated-properties-in-unreal-engine)
- [RPCs in Unreal Engine](https://dev.epicgames.com/documentation/en-us/unreal-engine/rpcs-in-unreal-engine)
- [Network Tips and Tricks](https://dev.epicgames.com/documentation/en-us/unreal-engine/multiplayer-tips-and-tricks-in-unreal-engine)

---

*This guide must be consulted when generating any networking or multiplayer code.*
