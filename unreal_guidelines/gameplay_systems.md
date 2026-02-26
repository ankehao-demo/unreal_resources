# Unreal Engine Gameplay Systems Guide

A comprehensive reference for Actor lifecycle, Components, Game Modes, Game State, and core gameplay framework patterns. Designed for LLM hallucination prevention and developer best practices.

---

## Table of Contents

1. [Actor Lifecycle](#actor-lifecycle)
2. [Components](#components)
3. [Game Framework Classes](#game-framework-classes)
4. [Spawning and Destruction](#spawning-and-destruction)
5. [Common Hallucinations](#common-hallucinations)
6. [Verification Checklist](#verification-checklist)

---

## Actor Lifecycle

### Initialization Order

Understanding the exact order of Actor initialization is critical. LLMs frequently hallucinate the order or assume constructors are safe for gameplay logic.

```
1. Constructor (UObject CDO creation)
2. PostInitProperties()
3. PostLoad() (for loaded actors) / PostActorCreated() (for spawned actors)
4. OnConstruction(const FTransform&) (called in editor and at runtime)
5. PreInitializeComponents()
6. InitializeComponents()
7. PostInitializeComponents()
8. BeginPlay()
9. Tick() (every frame, if enabled)
...
10. EndPlay(EEndPlayReason::Type)
11. Destroyed()
12. ~Destructor (garbage collected, timing undefined)
```

### Constructor Rules

❌ **WRONG: Gameplay logic in constructor**
```cpp
AMyActor::AMyActor()
{
    Health = 100.0f;
    GetWorld()->SpawnActor<AProjectile>();  // CRASH: GetWorld() is nullptr in constructor
    SetActorLocation(FVector(0, 0, 100));  // CRASH: Actor not in world yet
    
    APlayerController* PC = GetWorld()->GetFirstPlayerController();  // CRASH
}
```

✅ **CORRECT: Constructor for component creation only**
```cpp
AMyActor::AMyActor()
{
    PrimaryActorTick.bCanEverTick = true;
    
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
    MeshComponent->SetupAttachment(RootComponent);
    
    Health = 100.0f;  // Default values are fine
    bReplicates = true;  // Replication flags are fine
}
```

### What Goes Where

| Location | Safe Operations | Unsafe Operations |
|----------|----------------|-------------------|
| **Constructor** | CreateDefaultSubobject, set defaults, configure ticking/replication | GetWorld(), SpawnActor, GetOwner(), gameplay logic |
| **PostInitializeComponents** | Access components, set up component relationships | Access other actors, gameplay logic requiring world |
| **BeginPlay** | Full gameplay initialization, spawn actors, access world | Assume other actors have called BeginPlay (order undefined) |
| **Tick** | Per-frame gameplay logic, movement, checks | Heavy computation without delta-time scaling |
| **EndPlay** | Cleanup timers, unbind delegates, release resources | Access other actors (may already be destroyed) |

### BeginPlay Patterns

❌ **WRONG: Assuming BeginPlay order between actors**
```cpp
void AMyActor::BeginPlay()
{
    Super::BeginPlay();
    
    // WRONG: GameMode may not have called BeginPlay yet
    AMyGameMode* GM = Cast<AMyGameMode>(GetWorld()->GetAuthGameMode());
    GM->RegisterActor(this);  // GM->SomeArray may not be initialized
}
```

✅ **CORRECT: Defensive initialization**
```cpp
void AMyActor::BeginPlay()
{
    Super::BeginPlay();
    
    if (AMyGameMode* GM = Cast<AMyGameMode>(GetWorld()->GetAuthGameMode()))
    {
        GM->RegisterActor(this);
    }
    else
    {
        UE_LOG(LogTemp, Warning, TEXT("GameMode not available in BeginPlay"));
    }
}
```

### EndPlay Cleanup

❌ **WRONG: Forgetting to clean up**
```cpp
void AMyActor::BeginPlay()
{
    Super::BeginPlay();
    GetWorldTimerManager().SetTimer(TimerHandle, this, &AMyActor::OnTimer, 1.0f, true);
    SomeDelegate.AddDynamic(this, &AMyActor::OnEvent);
}
// No EndPlay override - timer and delegate leak!
```

✅ **CORRECT: Always clean up in EndPlay**
```cpp
void AMyActor::BeginPlay()
{
    Super::BeginPlay();
    GetWorldTimerManager().SetTimer(TimerHandle, this, &AMyActor::OnTimer, 1.0f, true);
    SomeDelegate.AddDynamic(this, &AMyActor::OnEvent);
}

void AMyActor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    GetWorldTimerManager().ClearTimer(TimerHandle);
    SomeDelegate.RemoveDynamic(this, &AMyActor::OnEvent);
    
    Super::EndPlay(EndPlayReason);
}
```

---

## Components

### Component Types and Hierarchy

| Component Type | Base Class | Purpose |
|---------------|------------|---------|
| Scene Component | `USceneComponent` | Has transform, can be attached |
| Actor Component | `UActorComponent` | No transform, logic-only |
| Primitive Component | `UPrimitiveComponent` | Renderable, has collision |
| Static Mesh | `UStaticMeshComponent` | Static geometry |
| Skeletal Mesh | `USkeletalMeshComponent` | Animated meshes |
| Capsule | `UCapsuleComponent` | Character collision |
| Audio | `UAudioComponent` | Sound playback |
| Particle System | `UNiagaraComponent` (UE5) | VFX |

### Creating Components

❌ **WRONG: Creating components outside constructor**
```cpp
void AMyActor::BeginPlay()
{
    Super::BeginPlay();
    
    // WRONG: CreateDefaultSubobject only works in constructor
    MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
}
```

✅ **CORRECT: CreateDefaultSubobject in constructor, NewObject at runtime**
```cpp
// Constructor: Use CreateDefaultSubobject for default components
AMyActor::AMyActor()
{
    MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
    MeshComponent->SetupAttachment(RootComponent);
}

// Runtime: Use NewObject + RegisterComponent for dynamic components
void AMyActor::AddDynamicComponent()
{
    UStaticMeshComponent* NewMesh = NewObject<UStaticMeshComponent>(this, TEXT("DynamicMesh"));
    NewMesh->SetupAttachment(RootComponent);
    NewMesh->RegisterComponent();
}
```

### Component Attachment

❌ **WRONG: Common attachment mistakes**
```cpp
AMyActor::AMyActor()
{
    MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
    // WRONG: No RootComponent set, mesh floats in space
    
    // WRONG: AttachTo is deprecated in UE5
    MeshComponent->AttachTo(RootComponent);
}
```

✅ **CORRECT: Proper attachment hierarchy**
```cpp
AMyActor::AMyActor()
{
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    
    MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
    MeshComponent->SetupAttachment(RootComponent);
    
    CollisionComponent = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Collision"));
    CollisionComponent->SetupAttachment(RootComponent);
}
```

### Component Activation and Deactivation

```cpp
// Deactivate a component (stops ticking, rendering, collision)
MyComponent->Deactivate();

// Reactivate
MyComponent->Activate();

// Check if active
if (MyComponent->IsActive())
{
    // Component is running
}

// Visibility control (rendering only)
MyMeshComponent->SetVisibility(false);
MyMeshComponent->SetHiddenInGame(true);

// Collision control
MyPrimitiveComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);
MyPrimitiveComponent->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
```

---

## Game Framework Classes

### Class Hierarchy and Responsibilities

```
UGameInstance
  - Persistent across level loads
  - Global game state, save/load, online subsystem

AGameModeBase / AGameMode
  - SERVER ONLY (never exists on clients)
  - Rules: scoring, win conditions, player spawning
  - AGameMode adds match state machine

AGameStateBase / AGameState
  - Replicated to ALL clients
  - Shared game state: score, time, player list
  - AGameState adds match state replication

APlayerController
  - One per human player
  - Input handling, HUD, camera management
  - Exists on server and owning client

APlayerState
  - Replicated to all clients
  - Per-player data: name, score, team
  - Persists across respawns (unlike Pawn)

APawn / ACharacter
  - Physical representation in the world
  - ACharacter adds CharacterMovementComponent
  - Possessed by PlayerController or AIController
```

### GameMode: Server-Only Authority

❌ **WRONG: Accessing GameMode on client**
```cpp
void AMyHUD::DrawHUD()
{
    // WRONG: GameMode does NOT exist on clients
    AMyGameMode* GM = Cast<AMyGameMode>(GetWorld()->GetAuthGameMode());
    FString Rules = GM->GetGameRules();  // CRASH on client: GM is nullptr
}
```

✅ **CORRECT: Use GameState for client-accessible data**
```cpp
// GameMode (server-only): Set the data
void AMyGameMode::StartMatch()
{
    if (AMyGameState* GS = GetGameState<AMyGameState>())
    {
        GS->SetMatchState(EMatchState::InProgress);
        GS->SetTimeLimit(600.0f);
    }
}

// GameState (replicated): Access from anywhere
void AMyHUD::DrawHUD()
{
    if (AMyGameState* GS = GetWorld()->GetGameState<AMyGameState>())
    {
        float TimeRemaining = GS->GetTimeRemaining();
        DrawText(FString::Printf(TEXT("Time: %.0f"), TimeRemaining), ...);
    }
}
```

### PlayerController vs Pawn

❌ **WRONG: Storing persistent data on Pawn**
```cpp
UCLASS()
class AMyCharacter : public ACharacter
{
    GENERATED_BODY()

    UPROPERTY(Replicated)
    int32 Score;  // WRONG: Lost when character dies and respawns

    UPROPERTY(Replicated)
    FString PlayerName;  // WRONG: Lost on respawn
};
```

✅ **CORRECT: Store persistent data on PlayerState**
```cpp
UCLASS()
class AMyPlayerState : public APlayerState
{
    GENERATED_BODY()

public:
    UPROPERTY(Replicated, BlueprintReadOnly)
    int32 Score;

    UPROPERTY(Replicated, BlueprintReadOnly)
    FString CustomPlayerName;

    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};

// Character references PlayerState for persistent data
void AMyCharacter::AddScore(int32 Points)
{
    if (AMyPlayerState* PS = GetPlayerState<AMyPlayerState>())
    {
        PS->Score += Points;
    }
}
```

### GameInstance: Persistent Across Levels

```cpp
UCLASS()
class UMyGameInstance : public UGameInstance
{
    GENERATED_BODY()

public:
    virtual void Init() override;

    UPROPERTY(BlueprintReadWrite)
    FString CurrentSaveSlot;

    UPROPERTY()
    TArray<FString> UnlockedLevels;

    UFUNCTION(BlueprintCallable)
    void SaveProgress();

    UFUNCTION(BlueprintCallable)
    void LoadProgress();
};

// Access from anywhere
UMyGameInstance* GI = Cast<UMyGameInstance>(GetGameInstance());
```

---

## Spawning and Destruction

### Spawning Actors

❌ **WRONG: Common spawning mistakes**
```cpp
// WRONG: Using NewObject for Actors
AActor* MyActor = NewObject<AMyActor>();  // NOT spawned in world

// WRONG: Ignoring spawn parameters
AMyActor* Actor = GetWorld()->SpawnActor<AMyActor>(AMyActor::StaticClass());
// May fail silently if spawn location is blocked
```

✅ **CORRECT: Proper spawning patterns**
```cpp
// Basic spawn
FActorSpawnParameters SpawnParams;
SpawnParams.Owner = this;
SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;

AMyActor* NewActor = GetWorld()->SpawnActor<AMyActor>(
    AMyActor::StaticClass(),
    &SpawnTransform,
    SpawnParams
);

if (NewActor)
{
    // Spawn succeeded
}

// Deferred spawn (configure before BeginPlay)
AMyActor* DeferredActor = GetWorld()->SpawnActorDeferred<AMyActor>(
    AMyActor::StaticClass(),
    SpawnTransform
);

if (DeferredActor)
{
    DeferredActor->CustomProperty = CustomValue;
    DeferredActor->FinishSpawning(SpawnTransform);
}
```

### Destroying Actors

❌ **WRONG: Direct delete or accessing after destroy**
```cpp
// WRONG: Never use C++ delete on Actors
delete MyActor;  // CRASH: UObjects are garbage collected

// WRONG: Using actor after Destroy
MyActor->Destroy();
MyActor->GetActorLocation();  // Undefined behavior - may still work briefly
```

✅ **CORRECT: Use Destroy() and validate**
```cpp
// Destroy an actor
if (IsValid(MyActor))
{
    MyActor->Destroy();
    MyActor = nullptr;  // Clear the reference
}

// Check validity before use
if (IsValid(MyActor))
{
    FVector Location = MyActor->GetActorLocation();
}

// Set lifespan for auto-destruction
MyProjectile->SetLifeSpan(5.0f);  // Destroyed after 5 seconds
```

### IsValid vs nullptr Check

❌ **WRONG: Only checking nullptr**
```cpp
if (MyActor != nullptr)
{
    // WRONG: Actor may be pending kill (Destroy called but not yet GC'd)
    MyActor->DoSomething();  // May crash or behave unexpectedly
}
```

✅ **CORRECT: Use IsValid() for UObjects**
```cpp
if (IsValid(MyActor))
{
    // Safe: Actor is not null AND not pending kill
    MyActor->DoSomething();
}

// For UPROPERTY pointers, also consider:
if (MyActorPtr.IsValid())  // For TWeakObjectPtr
{
    MyActorPtr->DoSomething();
}
```

---

## Common Hallucinations

### 1. GetWorld() in Constructor

❌ **HALLUCINATION:** LLMs frequently call `GetWorld()` in constructors.

**Reality:** `GetWorld()` returns `nullptr` during constructor execution because the Actor is not yet placed in a world.

### 2. Assuming BeginPlay Order

❌ **HALLUCINATION:** Assuming Actor A's BeginPlay runs before Actor B's.

**Reality:** BeginPlay order is **not deterministic** between different actors. Use events or delegates for cross-actor initialization.

### 3. CreateDefaultSubobject Outside Constructor

❌ **HALLUCINATION:** Calling `CreateDefaultSubobject` in BeginPlay or other runtime functions.

**Reality:** `CreateDefaultSubobject` only works during constructor execution. Use `NewObject` + `RegisterComponent()` for runtime component creation.

### 4. GameMode on Clients

❌ **HALLUCINATION:** Accessing GameMode from client code.

**Reality:** `AGameMode` / `AGameModeBase` only exists on the **server**. Use `AGameState` for data that clients need.

### 5. Confusing GetOwner() and GetInstigator()

❌ **HALLUCINATION:** Using `GetOwner()` to get the player who spawned a projectile.

**Reality:**
- `GetOwner()` returns the Actor that spawned this Actor (via `SpawnParams.Owner`)
- `GetInstigator()` returns the Pawn responsible for the action
- These are often different actors

### 6. Tick Without Delta Time

❌ **HALLUCINATION:** Frame-rate dependent movement in Tick.
```cpp
void AMyActor::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    AddActorWorldOffset(FVector(5.0f, 0, 0));  // WRONG: Speed varies with framerate
}
```

✅ **CORRECT:**
```cpp
void AMyActor::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    AddActorWorldOffset(FVector(Speed * DeltaTime, 0, 0));  // Frame-rate independent
}
```

---

## Verification Checklist

### Before Generating Gameplay Code

```
[ ] Is GetWorld() being called outside the constructor?
[ ] Is CreateDefaultSubobject only called in the constructor?
[ ] Is BeginPlay calling Super::BeginPlay() first?
[ ] Is EndPlay cleaning up timers, delegates, and references?
[ ] Is persistent data stored on PlayerState (not Pawn)?
[ ] Is server-only logic using GameMode (not GameState)?
[ ] Is client-accessible data on GameState (not GameMode)?
[ ] Are spawned actors checked for nullptr after SpawnActor?
[ ] Is IsValid() used instead of just nullptr checks for UObjects?
[ ] Is Tick() using DeltaTime for movement/timing?
[ ] Are dynamic components using NewObject + RegisterComponent?
[ ] Is SetupAttachment used (not deprecated AttachTo)?
```

### Red Flags: Stop and Verify

- `GetWorld()` in a constructor
- `CreateDefaultSubobject` outside constructor
- `GetAuthGameMode()` on client code path
- `delete` on a UObject
- Tick logic without DeltaTime multiplication
- Storing player progression data on APawn/ACharacter

---

## References

- [Actors in Unreal Engine](https://dev.epicgames.com/documentation/en-us/unreal-engine/actors-in-unreal-engine)
- [Components in Unreal Engine](https://dev.epicgames.com/documentation/en-us/unreal-engine/components-in-unreal-engine)
- [Gameplay Framework](https://dev.epicgames.com/documentation/en-us/unreal-engine/gameplay-framework-in-unreal-engine)
- [Unreal Engine Source: Actor.h](https://github.com/EpicGames/UnrealEngine)

---

*This guide must be consulted when generating Actor, Component, or gameplay framework code.*
