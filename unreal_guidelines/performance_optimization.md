# Unreal Engine Performance Optimization Guide

A comprehensive reference for profiling tools, common bottlenecks, tick optimization, memory management, and rendering performance. Designed for LLM hallucination prevention.

---

## Table of Contents

1. [Profiling Tools](#profiling-tools)
2. [Tick Optimization](#tick-optimization)
3. [Memory Management](#memory-management)
4. [Rendering Performance](#rendering-performance)
5. [Blueprint vs C++ Performance](#blueprint-vs-c-performance)
6. [Common Bottlenecks](#common-bottlenecks)
7. [Garbage Collection](#garbage-collection)
8. [Verification Checklist](#verification-checklist)

---

## Profiling Tools

### Built-in Profiling Commands

```cpp
// Console commands for runtime profiling
stat unit        // Frame time breakdown (Game, Draw, GPU, RHIT)
stat fps         // FPS counter
stat game        // Game thread timing
stat scenerendering  // Rendering stats
stat memory      // Memory overview
stat particles   // Particle system stats
stat streaming   // Texture streaming stats
stat unitgraph   // Frame time graph

// Unreal Insights (UE5 preferred profiler)
// Launch with: -trace=cpu,gpu,frame,bookmark,memory
// Or enable at runtime:
Trace.Start     // Start trace
Trace.Stop      // Stop trace
```

### Stat Tracking in Code

```cpp
// Declare a stat group
DECLARE_STATS_GROUP(TEXT("MyGame"), STATGROUP_MyGame, STATCAT_Advanced);

// Declare individual stats
DECLARE_CYCLE_STAT(TEXT("Update AI"), STAT_UpdateAI, STATGROUP_MyGame);
DECLARE_DWORD_COUNTER_STAT(TEXT("Active Enemies"), STAT_ActiveEnemies, STATGROUP_MyGame);

// Use in code
void AMyAIManager::UpdateAI()
{
    SCOPE_CYCLE_COUNTER(STAT_UpdateAI);
    
    SET_DWORD_STAT(STAT_ActiveEnemies, ActiveEnemyCount);
    
    // ... AI update logic
}
```

### CSV Profiling

```cpp
// Enable CSV profiling for detailed frame analysis
CSV_DEFINE_CATEGORY(MyGamePerf, true);

void AMyActor::ExpensiveFunction()
{
    CSV_SCOPED_TIMING_STAT(MyGamePerf, ExpensiveFunction);
    // ... function body
}

// Console: csvprofile start / csvprofile stop
```

---

## Tick Optimization

### Disable Tick When Not Needed

❌ **WRONG: All actors ticking by default**
```cpp
AMyActor::AMyActor()
{
    PrimaryActorTick.bCanEverTick = true;
    // Ticks every frame even when doing nothing
}

void AMyActor::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    
    if (bIsActive)
    {
        DoWork();  // Only does work sometimes, but ticks always
    }
}
```

✅ **CORRECT: Enable/disable tick dynamically**
```cpp
AMyActor::AMyActor()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = false;  // Start disabled
}

void AMyActor::Activate()
{
    bIsActive = true;
    SetActorTickEnabled(true);  // Enable tick only when needed
}

void AMyActor::Deactivate()
{
    bIsActive = false;
    SetActorTickEnabled(false);  // Disable when not needed
}

void AMyActor::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    DoWork();  // Always does work when ticking
}
```

### Reduce Tick Frequency

```cpp
AMyActor::AMyActor()
{
    PrimaryActorTick.bCanEverTick = true;
    
    // Tick every 0.5 seconds instead of every frame
    PrimaryActorTick.TickInterval = 0.5f;
}
```

### Use Timers Instead of Tick

❌ **WRONG: Polling in Tick**
```cpp
void AMyActor::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    
    // Checking every frame for something that changes rarely
    if (GetDistanceTo(Target) < 100.0f)
    {
        OnReachedTarget();
    }
}
```

✅ **CORRECT: Use timers for periodic checks**
```cpp
void AMyActor::BeginPlay()
{
    Super::BeginPlay();
    
    // Check every 0.25 seconds instead of every frame
    GetWorldTimerManager().SetTimer(
        CheckTimerHandle,
        this,
        &AMyActor::CheckDistance,
        0.25f,
        true  // Looping
    );
}

void AMyActor::CheckDistance()
{
    if (IsValid(Target) && GetDistanceTo(Target) < 100.0f)
    {
        OnReachedTarget();
        GetWorldTimerManager().ClearTimer(CheckTimerHandle);
    }
}

void AMyActor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    GetWorldTimerManager().ClearTimer(CheckTimerHandle);
    Super::EndPlay(EndPlayReason);
}
```

### Use Events Instead of Polling

❌ **WRONG: Polling for state changes**
```cpp
void AMyActor::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    
    float CurrentHealth = GetHealth();
    if (CurrentHealth != LastHealth)
    {
        OnHealthChanged(CurrentHealth);
        LastHealth = CurrentHealth;
    }
}
```

✅ **CORRECT: Event-driven approach**
```cpp
// Use delegates for state change notification
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnHealthChanged, float, NewHealth);

void AMyCharacter::SetHealth(float NewHealth)
{
    float OldHealth = Health;
    Health = FMath::Clamp(NewHealth, 0.0f, MaxHealth);
    
    if (Health != OldHealth)
    {
        OnHealthChanged.Broadcast(Health);
    }
}

// Listener binds once, no per-frame polling
void AMyHUD::BeginPlay()
{
    Super::BeginPlay();
    
    if (AMyCharacter* Character = Cast<AMyCharacter>(GetOwningPawn()))
    {
        Character->OnHealthChanged.AddDynamic(this, &AMyHUD::UpdateHealthBar);
    }
}
```

---

## Memory Management

### Avoid Per-Frame Allocations

❌ **WRONG: Allocating in Tick**
```cpp
void AMyActor::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    
    // WRONG: Allocates a new array every frame
    TArray<AActor*> NearbyActors;
    UGameplayStatics::GetAllActorsOfClass(GetWorld(), AActor::StaticClass(), NearbyActors);
    
    // WRONG: Creates new FString every frame
    FString DebugText = FString::Printf(TEXT("Position: %s"), *GetActorLocation().ToString());
    GEngine->AddOnScreenDebugMessage(-1, 0.0f, FColor::Green, DebugText);
}
```

✅ **CORRECT: Pre-allocate and reuse**
```cpp
// Header
TArray<AActor*> CachedNearbyActors;
FTimerHandle ProximityCheckTimer;

// Source
void AMyActor::BeginPlay()
{
    Super::BeginPlay();
    CachedNearbyActors.Reserve(50);  // Pre-allocate
    
    GetWorldTimerManager().SetTimer(ProximityCheckTimer, this,
        &AMyActor::UpdateNearbyActors, 0.5f, true);
}

void AMyActor::UpdateNearbyActors()
{
    CachedNearbyActors.Reset();  // Reuse existing allocation
    UGameplayStatics::GetAllActorsOfClass(GetWorld(), AEnemy::StaticClass(), CachedNearbyActors);
}
```

### Object Pooling

```cpp
UCLASS()
class AProjectilePool : public AActor
{
    GENERATED_BODY()

public:
    UPROPERTY(EditDefaultsOnly)
    TSubclassOf<AProjectile> ProjectileClass;

    UPROPERTY(EditDefaultsOnly)
    int32 PoolSize = 50;

    AProjectile* GetProjectile();
    void ReturnProjectile(AProjectile* Projectile);

private:
    TArray<AProjectile*> AvailableProjectiles;
    TArray<AProjectile*> ActiveProjectiles;
};

AProjectile* AProjectilePool::GetProjectile()
{
    if (AvailableProjectiles.Num() > 0)
    {
        AProjectile* Projectile = AvailableProjectiles.Pop();
        Projectile->SetActorHiddenInGame(false);
        Projectile->SetActorEnableCollision(true);
        Projectile->SetActorTickEnabled(true);
        ActiveProjectiles.Add(Projectile);
        return Projectile;
    }
    
    UE_LOG(LogTemp, Warning, TEXT("Projectile pool exhausted!"));
    return nullptr;
}

void AProjectilePool::ReturnProjectile(AProjectile* Projectile)
{
    ActiveProjectiles.Remove(Projectile);
    Projectile->SetActorHiddenInGame(true);
    Projectile->SetActorEnableCollision(false);
    Projectile->SetActorTickEnabled(false);
    AvailableProjectiles.Add(Projectile);
}
```

---

## Rendering Performance

### Draw Call Optimization

```cpp
// Use Instanced Static Meshes for repeated geometry
UPROPERTY(VisibleAnywhere)
TObjectPtr<UInstancedStaticMeshComponent> InstancedMesh;

void AMyActor::PopulateInstances()
{
    for (int32 i = 0; i < 1000; ++i)
    {
        FTransform InstanceTransform;
        InstanceTransform.SetLocation(FVector(i * 100.0f, 0, 0));
        InstancedMesh->AddInstance(InstanceTransform);
    }
    // 1000 meshes, 1 draw call instead of 1000
}
```

### LOD and Culling

```cpp
// Set up distance-based LOD programmatically
void AMyActor::SetupLOD()
{
    if (UStaticMeshComponent* Mesh = FindComponentByClass<UStaticMeshComponent>())
    {
        // Screen size thresholds for LOD transitions
        Mesh->SetForcedLodModel(0);  // Don't force a specific LOD
    }
}

// Occlusion culling settings
AMyActor::AMyActor()
{
    // Allow the engine to skip rendering when occluded
    // Default behavior - don't disable unless you have a reason
}
```

### Collision Optimization

❌ **WRONG: Complex collision on everything**
```cpp
// WRONG: Using complex collision for simple shapes
MeshComponent->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
MeshComponent->bUseComplexAsSimpleCollision = true;  // Expensive for physics
```

✅ **CORRECT: Use simple collision shapes**
```cpp
// Use simple collision (boxes, capsules, spheres) for physics
UCapsuleComponent* Collision = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Collision"));
Collision->SetCapsuleRadius(50.0f);
Collision->SetCapsuleHalfHeight(100.0f);
Collision->SetCollisionProfileName(TEXT("Pawn"));

// Use complex collision only for line traces when needed
MeshComponent->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
MeshComponent->bUseComplexAsSimpleCollision = false;
```

---

## Blueprint vs C++ Performance

### When to Use C++

| Scenario | Recommendation |
|----------|---------------|
| Per-frame calculations | C++ (10-100x faster than Blueprint) |
| Math-heavy operations | C++ |
| Large loop iterations | C++ |
| Gameplay logic | Blueprint or C++ (both fine) |
| UI/HUD logic | Blueprint (faster iteration) |
| Prototyping | Blueprint first, C++ if needed |
| Event responses | Blueprint (fine for one-time events) |

### Nativize Hot Paths

```cpp
// Expose complex logic to Blueprint while keeping performance
UCLASS(Blueprintable)
class AMyEnemy : public ACharacter
{
    GENERATED_BODY()

public:
    // Heavy computation in C++
    UFUNCTION(BlueprintCallable, Category = "AI")
    AActor* FindNearestTarget();

    // Blueprint handles high-level behavior
    UFUNCTION(BlueprintImplementableEvent, Category = "AI")
    void OnTargetFound(AActor* Target);
};
```

---

## Common Bottlenecks

### 1. GetAllActorsOfClass Every Frame

❌ **WRONG:**
```cpp
void AMyActor::Tick(float DeltaTime)
{
    TArray<AActor*> AllEnemies;
    UGameplayStatics::GetAllActorsOfClass(GetWorld(), AEnemy::StaticClass(), AllEnemies);
    // Iterates EVERY actor in the world every frame
}
```

✅ **CORRECT: Cache and maintain a list**
```cpp
// GameMode/Manager maintains the list
void AMyGameMode::RegisterEnemy(AEnemy* Enemy) { ActiveEnemies.Add(Enemy); }
void AMyGameMode::UnregisterEnemy(AEnemy* Enemy) { ActiveEnemies.Remove(Enemy); }

// Enemy registers itself
void AEnemy::BeginPlay()
{
    Super::BeginPlay();
    if (AMyGameMode* GM = GetWorld()->GetAuthGameMode<AMyGameMode>())
    {
        GM->RegisterEnemy(this);
    }
}
```

### 2. String Operations in Tick

❌ **WRONG:**
```cpp
void AMyActor::Tick(float DeltaTime)
{
    FString Name = GetName();
    FString Tag = FString::Printf(TEXT("%s_%d"), *Name, FrameCount);
    // String allocation + formatting every frame
}
```

✅ **CORRECT: Use FName for comparisons, cache strings**
```cpp
// Use FName for identity (hashed, O(1) comparison)
static const FName EnemyTag(TEXT("Enemy"));
if (OtherActor->ActorHasTag(EnemyTag))
{
    // Fast tag check
}
```

### 3. Complex Traces Every Frame

❌ **WRONG:**
```cpp
void AMyActor::Tick(float DeltaTime)
{
    // Expensive: sphere trace with complex collision every frame
    TArray<FHitResult> Hits;
    UKismetSystemLibrary::SphereTraceMulti(
        GetWorld(), Start, End, 500.0f,
        ETraceTypeQuery::TraceTypeQuery1,
        true,  // bTraceComplex = true (EXPENSIVE)
        TArray<AActor*>(),
        EDrawDebugTrace::None,
        Hits, true
    );
}
```

✅ **CORRECT: Optimize trace parameters**
```cpp
void AMyActor::PerformPeriodicTrace()
{
    // Use channel-based trace (faster than object trace)
    FCollisionQueryParams QueryParams;
    QueryParams.AddIgnoredActor(this);
    QueryParams.bTraceComplex = false;  // Simple collision only
    QueryParams.bReturnPhysicalMaterial = false;  // Skip if not needed

    FHitResult Hit;
    GetWorld()->LineTraceSingleByChannel(
        Hit, Start, End,
        ECC_Visibility,
        QueryParams
    );
}
```

### 4. Spawning/Destroying Frequently

❌ **WRONG:** Spawn and destroy projectiles every shot.

✅ **CORRECT:** Use object pooling (see Memory Management section).

### 5. Unnecessary Component Ticking

```cpp
AMyActor::AMyActor()
{
    MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
    // Static meshes don't need to tick
    MeshComponent->PrimaryComponentTick.bCanEverTick = false;
}
```

---

## Garbage Collection

### Understanding GC Impact

```cpp
// GC runs periodically and can cause hitches
// Minimize GC pressure by:

// 1. Reducing UObject allocations per frame
// 2. Using UPROPERTY() to prevent premature collection
// 3. Not creating/destroying UObjects rapidly

// Console commands:
// obj gc           - Force garbage collection
// gc.MaxFPS        - Adjust GC timing
// gc.TimeBetweenPurgingPendingKillObjects  - GC frequency
```

### Prevent GC Hitches

❌ **WRONG: Rapid UObject creation**
```cpp
void AMyActor::Tick(float DeltaTime)
{
    // WRONG: Creates a new UObject every frame
    UMyDataObject* Data = NewObject<UMyDataObject>();
    ProcessData(Data);
    // Object becomes garbage, GC must clean it up
}
```

✅ **CORRECT: Reuse objects or use non-UObject types**
```cpp
// Option 1: Reuse UObjects
UPROPERTY()
TObjectPtr<UMyDataObject> CachedData;

void AMyActor::BeginPlay()
{
    Super::BeginPlay();
    CachedData = NewObject<UMyDataObject>(this);
}

void AMyActor::Tick(float DeltaTime)
{
    CachedData->Reset();
    ProcessData(CachedData);
}

// Option 2: Use FStruct instead of UObject for transient data
USTRUCT()
struct FMyData
{
    GENERATED_BODY()
    
    float Value;
    FString Name;
};

void AMyActor::Tick(float DeltaTime)
{
    FMyData Data;  // Stack-allocated, no GC overhead
    ProcessData(Data);
}
```

---

## Verification Checklist

### Performance Review Checklist

```
[ ] Are unnecessary Tick functions disabled?
[ ] Is Tick used only when event-driven alternatives aren't possible?
[ ] Are per-frame allocations minimized (no TArray/FString creation in Tick)?
[ ] Is GetAllActorsOfClass avoided in Tick (use cached lists)?
[ ] Are traces using simple collision (bTraceComplex = false)?
[ ] Are frequently spawned/destroyed objects pooled?
[ ] Is Instanced Static Mesh used for repeated geometry?
[ ] Are string comparisons using FName instead of FString?
[ ] Are UObject allocations minimized per frame?
[ ] Are components that don't need ticking set to bCanEverTick = false?
[ ] Are timers used for periodic checks instead of Tick polling?
[ ] Are delegates used for state change notification instead of polling?
[ ] Is collision complexity appropriate (simple shapes for physics)?
[ ] Are computation-heavy operations in C++ (not Blueprint)?
```

---

## References

- [Performance and Profiling in Unreal Engine](https://dev.epicgames.com/documentation/en-us/unreal-engine/performance-and-profiling-in-unreal-engine)
- [Unreal Insights](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-insights-in-unreal-engine)
- [CPU Profiling](https://dev.epicgames.com/documentation/en-us/unreal-engine/cpu-profiling-in-unreal-engine)
- [GPU Profiling](https://dev.epicgames.com/documentation/en-us/unreal-engine/gpu-profiling-in-unreal-engine)

---

*This guide must be consulted when optimizing Unreal Engine game performance.*
