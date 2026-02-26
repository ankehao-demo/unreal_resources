# Unreal Engine Practical Examples

Complete, working code examples for common game mechanics and integration patterns. All examples follow UE5 conventions and best practices.

---

## Table of Contents

1. [Health System](#health-system)
2. [Inventory System](#inventory-system)
3. [AI Behavior (Simple Enemy)](#ai-behavior-simple-enemy)
4. [Projectile System](#projectile-system)
5. [Interaction System](#interaction-system)
6. [Audio Integration](#audio-integration)
7. [UI/HUD Integration](#uihud-integration)
8. [Timer and Cooldown Patterns](#timer-and-cooldown-patterns)
9. [Save/Load System](#saveload-system)
10. [Damage System with Damage Types](#damage-system-with-damage-types)

---

## Health System

### Complete Health Component

```cpp
// HealthComponent.h
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "HealthComponent.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(
    FOnHealthChanged, UHealthComponent*, HealthComp,
    float, Health, float, HealthDelta, const AController*, InstigatedBy);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(
    FOnDeath, UHealthComponent*, HealthComp);

UCLASS(ClassGroup = (Custom), meta = (BlueprintSpawnableComponent))
class MYGAME_API UHealthComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UHealthComponent();

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Health")
    float MaxHealth;

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnHealthChanged OnHealthChanged;

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnDeath OnDeath;

    UFUNCTION(BlueprintCallable, Category = "Health")
    void ApplyDamage(float DamageAmount, AController* InstigatedBy);

    UFUNCTION(BlueprintCallable, Category = "Health")
    void Heal(float HealAmount);

    UFUNCTION(BlueprintPure, Category = "Health")
    float GetHealth() const { return Health; }

    UFUNCTION(BlueprintPure, Category = "Health")
    float GetHealthPercent() const;

    UFUNCTION(BlueprintPure, Category = "Health")
    bool IsAlive() const { return Health > 0.0f; }

protected:
    virtual void BeginPlay() override;

    UPROPERTY(ReplicatedUsing = OnRep_Health)
    float Health;

    UFUNCTION()
    void OnRep_Health(float OldHealth);

    virtual void GetLifetimeReplicatedProps(
        TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};
```

```cpp
// HealthComponent.cpp
#include "HealthComponent.h"
#include "Net/UnrealNetwork.h"

UHealthComponent::UHealthComponent()
{
    MaxHealth = 100.0f;
    Health = MaxHealth;
    SetIsReplicatedByDefault(true);
}

void UHealthComponent::BeginPlay()
{
    Super::BeginPlay();
    Health = MaxHealth;
}

void UHealthComponent::GetLifetimeReplicatedProps(
    TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(UHealthComponent, Health);
}

void UHealthComponent::ApplyDamage(float DamageAmount, AController* InstigatedBy)
{
    if (DamageAmount <= 0.0f || !IsAlive())
    {
        return;
    }

    // Only apply damage on server
    if (GetOwner() && !GetOwner()->HasAuthority())
    {
        return;
    }

    float OldHealth = Health;
    Health = FMath::Clamp(Health - DamageAmount, 0.0f, MaxHealth);
    float Delta = Health - OldHealth;

    OnHealthChanged.Broadcast(this, Health, Delta, InstigatedBy);

    if (Health <= 0.0f)
    {
        OnDeath.Broadcast(this);
    }
}

void UHealthComponent::Heal(float HealAmount)
{
    if (HealAmount <= 0.0f || !IsAlive())
    {
        return;
    }

    float OldHealth = Health;
    Health = FMath::Clamp(Health + HealAmount, 0.0f, MaxHealth);
    float Delta = Health - OldHealth;

    OnHealthChanged.Broadcast(this, Health, Delta, nullptr);
}

float UHealthComponent::GetHealthPercent() const
{
    return MaxHealth > 0.0f ? Health / MaxHealth : 0.0f;
}

void UHealthComponent::OnRep_Health(float OldHealth)
{
    float Delta = Health - OldHealth;
    OnHealthChanged.Broadcast(this, Health, Delta, nullptr);

    if (Health <= 0.0f && OldHealth > 0.0f)
    {
        OnDeath.Broadcast(this);
    }
}
```

---

## Inventory System

### Simple Inventory Component

```cpp
// InventoryComponent.h
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "InventoryComponent.generated.h"

USTRUCT(BlueprintType)
struct FInventoryItem
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Item")
    FName ItemID;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Item")
    int32 Quantity;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Item")
    int32 MaxStackSize;

    FInventoryItem()
        : ItemID(NAME_None), Quantity(0), MaxStackSize(99) {}

    FInventoryItem(FName InID, int32 InQuantity, int32 InMaxStack = 99)
        : ItemID(InID), Quantity(InQuantity), MaxStackSize(InMaxStack) {}
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnInventoryChanged);

UCLASS(ClassGroup = (Custom), meta = (BlueprintSpawnableComponent))
class MYGAME_API UInventoryComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UInventoryComponent();

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Inventory")
    int32 MaxSlots;

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnInventoryChanged OnInventoryChanged;

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    bool AddItem(FName ItemID, int32 Quantity);

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    bool RemoveItem(FName ItemID, int32 Quantity);

    UFUNCTION(BlueprintPure, Category = "Inventory")
    int32 GetItemCount(FName ItemID) const;

    UFUNCTION(BlueprintPure, Category = "Inventory")
    bool HasItem(FName ItemID, int32 Quantity = 1) const;

    UFUNCTION(BlueprintPure, Category = "Inventory")
    const TArray<FInventoryItem>& GetItems() const { return Items; }

protected:
    UPROPERTY(Replicated)
    TArray<FInventoryItem> Items;

    virtual void GetLifetimeReplicatedProps(
        TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};
```

```cpp
// InventoryComponent.cpp
#include "InventoryComponent.h"
#include "Net/UnrealNetwork.h"

UInventoryComponent::UInventoryComponent()
{
    MaxSlots = 20;
    SetIsReplicatedByDefault(true);
}

void UInventoryComponent::GetLifetimeReplicatedProps(
    TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(UInventoryComponent, Items);
}

bool UInventoryComponent::AddItem(FName ItemID, int32 Quantity)
{
    if (Quantity <= 0)
    {
        return false;
    }

    // Try to stack with existing item
    for (FInventoryItem& Item : Items)
    {
        if (Item.ItemID == ItemID && Item.Quantity < Item.MaxStackSize)
        {
            int32 SpaceAvailable = Item.MaxStackSize - Item.Quantity;
            int32 ToAdd = FMath::Min(Quantity, SpaceAvailable);
            Item.Quantity += ToAdd;
            Quantity -= ToAdd;

            if (Quantity <= 0)
            {
                OnInventoryChanged.Broadcast();
                return true;
            }
        }
    }

    // Add new stacks for remaining quantity
    while (Quantity > 0 && Items.Num() < MaxSlots)
    {
        FInventoryItem NewItem(ItemID, FMath::Min(Quantity, 99));
        Items.Add(NewItem);
        Quantity -= NewItem.Quantity;
    }

    OnInventoryChanged.Broadcast();
    return Quantity <= 0;
}

bool UInventoryComponent::RemoveItem(FName ItemID, int32 Quantity)
{
    if (!HasItem(ItemID, Quantity))
    {
        return false;
    }

    for (int32 i = Items.Num() - 1; i >= 0 && Quantity > 0; --i)
    {
        if (Items[i].ItemID == ItemID)
        {
            int32 ToRemove = FMath::Min(Quantity, Items[i].Quantity);
            Items[i].Quantity -= ToRemove;
            Quantity -= ToRemove;

            if (Items[i].Quantity <= 0)
            {
                Items.RemoveAt(i);
            }
        }
    }

    OnInventoryChanged.Broadcast();
    return true;
}

int32 UInventoryComponent::GetItemCount(FName ItemID) const
{
    int32 Total = 0;
    for (const FInventoryItem& Item : Items)
    {
        if (Item.ItemID == ItemID)
        {
            Total += Item.Quantity;
        }
    }
    return Total;
}

bool UInventoryComponent::HasItem(FName ItemID, int32 Quantity) const
{
    return GetItemCount(ItemID) >= Quantity;
}
```

---

## AI Behavior (Simple Enemy)

### Patrol and Chase AI

```cpp
// SimpleEnemyAI.h
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "SimpleEnemyAI.generated.h"

UENUM(BlueprintType)
enum class EEnemyState : uint8
{
    Idle,
    Patrolling,
    Chasing,
    Attacking,
    Dead
};

UCLASS()
class MYGAME_API ASimpleEnemyAI : public ACharacter
{
    GENERATED_BODY()

public:
    ASimpleEnemyAI();

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
    float DetectionRadius;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
    float AttackRadius;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
    float PatrolSpeed;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
    float ChaseSpeed;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
    TArray<FVector> PatrolPoints;

protected:
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaTime) override;

    UPROPERTY(BlueprintReadOnly, Category = "AI")
    EEnemyState CurrentState;

    UPROPERTY()
    TObjectPtr<AActor> TargetActor;

    int32 CurrentPatrolIndex;

    void UpdateIdle(float DeltaTime);
    void UpdatePatrol(float DeltaTime);
    void UpdateChase(float DeltaTime);

    AActor* FindNearestPlayer() const;
    void MoveToLocation(FVector Location, float Speed);
};
```

```cpp
// SimpleEnemyAI.cpp
#include "SimpleEnemyAI.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"

ASimpleEnemyAI::ASimpleEnemyAI()
{
    PrimaryActorTick.bCanEverTick = true;
    DetectionRadius = 1500.0f;
    AttackRadius = 200.0f;
    PatrolSpeed = 200.0f;
    ChaseSpeed = 450.0f;
    CurrentState = EEnemyState::Idle;
    CurrentPatrolIndex = 0;
}

void ASimpleEnemyAI::BeginPlay()
{
    Super::BeginPlay();

    if (PatrolPoints.Num() > 0)
    {
        CurrentState = EEnemyState::Patrolling;
    }
}

void ASimpleEnemyAI::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);

    switch (CurrentState)
    {
    case EEnemyState::Idle:
        UpdateIdle(DeltaTime);
        break;
    case EEnemyState::Patrolling:
        UpdatePatrol(DeltaTime);
        break;
    case EEnemyState::Chasing:
        UpdateChase(DeltaTime);
        break;
    default:
        break;
    }
}

void ASimpleEnemyAI::UpdateIdle(float DeltaTime)
{
    AActor* Player = FindNearestPlayer();
    if (IsValid(Player))
    {
        float Distance = FVector::Dist(GetActorLocation(), Player->GetActorLocation());
        if (Distance <= DetectionRadius)
        {
            TargetActor = Player;
            CurrentState = EEnemyState::Chasing;
        }
    }
}

void ASimpleEnemyAI::UpdatePatrol(float DeltaTime)
{
    if (!PatrolPoints.IsValidIndex(CurrentPatrolIndex))
    {
        return;
    }

    // Check for player detection
    AActor* Player = FindNearestPlayer();
    if (IsValid(Player))
    {
        float Distance = FVector::Dist(GetActorLocation(), Player->GetActorLocation());
        if (Distance <= DetectionRadius)
        {
            TargetActor = Player;
            CurrentState = EEnemyState::Chasing;
            return;
        }
    }

    // Move to patrol point
    FVector TargetPoint = PatrolPoints[CurrentPatrolIndex];
    MoveToLocation(TargetPoint, PatrolSpeed);

    // Check if reached patrol point
    float DistToPoint = FVector::Dist2D(GetActorLocation(), TargetPoint);
    if (DistToPoint < 100.0f)
    {
        CurrentPatrolIndex = (CurrentPatrolIndex + 1) % PatrolPoints.Num();
    }
}

void ASimpleEnemyAI::UpdateChase(float DeltaTime)
{
    if (!IsValid(TargetActor))
    {
        CurrentState = PatrolPoints.Num() > 0 ? EEnemyState::Patrolling : EEnemyState::Idle;
        return;
    }

    float Distance = FVector::Dist(GetActorLocation(), TargetActor->GetActorLocation());

    if (Distance > DetectionRadius * 1.5f)
    {
        // Lost target
        TargetActor = nullptr;
        CurrentState = PatrolPoints.Num() > 0 ? EEnemyState::Patrolling : EEnemyState::Idle;
    }
    else if (Distance <= AttackRadius)
    {
        CurrentState = EEnemyState::Attacking;
    }
    else
    {
        MoveToLocation(TargetActor->GetActorLocation(), ChaseSpeed);
    }
}

AActor* ASimpleEnemyAI::FindNearestPlayer() const
{
    return UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
}

void ASimpleEnemyAI::MoveToLocation(FVector Location, float Speed)
{
    FVector Direction = (Location - GetActorLocation()).GetSafeNormal2D();
    GetCharacterMovement()->MaxWalkSpeed = Speed;
    AddMovementInput(Direction, 1.0f);

    // Face movement direction
    if (!Direction.IsNearlyZero())
    {
        FRotator TargetRotation = Direction.Rotation();
        SetActorRotation(FMath::RInterpTo(GetActorRotation(), TargetRotation,
            GetWorld()->GetDeltaSeconds(), 5.0f));
    }
}
```

---

## Projectile System

### Poolable Projectile

```cpp
// Projectile.h
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Projectile.generated.h"

UCLASS()
class MYGAME_API AProjectile : public AActor
{
    GENERATED_BODY()

public:
    AProjectile();

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Projectile")
    float Speed;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Projectile")
    float Damage;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Projectile")
    float LifeSpan;

    UFUNCTION(BlueprintCallable, Category = "Projectile")
    void FireInDirection(FVector Direction);

    void ResetProjectile();

protected:
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaTime) override;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
    TObjectPtr<USphereComponent> CollisionComponent;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
    TObjectPtr<UStaticMeshComponent> MeshComponent;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
    TObjectPtr<UProjectileMovementComponent> ProjectileMovement;

    UFUNCTION()
    void OnHit(UPrimitiveComponent* HitComp, AActor* OtherActor,
        UPrimitiveComponent* OtherComp, FVector NormalImpulse,
        const FHitResult& Hit);
};
```

```cpp
// Projectile.cpp
#include "Projectile.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/ProjectileMovementComponent.h"

AProjectile::AProjectile()
{
    PrimaryActorTick.bCanEverTick = false;
    Speed = 3000.0f;
    Damage = 25.0f;
    LifeSpan = 3.0f;

    CollisionComponent = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
    CollisionComponent->SetSphereRadius(10.0f);
    CollisionComponent->SetCollisionProfileName(TEXT("Projectile"));
    RootComponent = CollisionComponent;

    MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
    MeshComponent->SetupAttachment(RootComponent);
    MeshComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);

    ProjectileMovement = CreateDefaultSubobject<UProjectileMovementComponent>(TEXT("Movement"));
    ProjectileMovement->InitialSpeed = Speed;
    ProjectileMovement->MaxSpeed = Speed;
    ProjectileMovement->bRotationFollowsVelocity = true;
    ProjectileMovement->ProjectileGravityScale = 0.0f;
}

void AProjectile::BeginPlay()
{
    Super::BeginPlay();
    CollisionComponent->OnComponentHit.AddDynamic(this, &AProjectile::OnHit);
    SetLifeSpan(LifeSpan);
}

void AProjectile::FireInDirection(FVector Direction)
{
    ProjectileMovement->Velocity = Direction.GetSafeNormal() * Speed;
}

void AProjectile::OnHit(UPrimitiveComponent* HitComp, AActor* OtherActor,
    UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit)
{
    if (!IsValid(OtherActor) || OtherActor == GetOwner())
    {
        return;
    }

    // Apply damage via Unreal's damage system
    UGameplayStatics::ApplyDamage(
        OtherActor, Damage, GetInstigatorController(), this, nullptr);

    Destroy();
}

void AProjectile::ResetProjectile()
{
    SetActorLocation(FVector::ZeroVector);
    SetActorRotation(FRotator::ZeroRotator);
    ProjectileMovement->StopMovementImmediately();
}
```

---

## Interaction System

### Interface-Based Interaction

```cpp
// InteractableInterface.h
#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "InteractableInterface.generated.h"

UINTERFACE(MinimalAPI, Blueprintable)
class UInteractable : public UInterface
{
    GENERATED_BODY()
};

class IInteractable
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "Interaction")
    void Interact(AActor* Interactor);

    UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "Interaction")
    FText GetInteractionText() const;

    UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "Interaction")
    bool CanInteract(AActor* Interactor) const;
};
```

```cpp
// InteractionComponent.h - Attach to player character
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "InteractionComponent.generated.h"

UCLASS(ClassGroup = (Custom), meta = (BlueprintSpawnableComponent))
class MYGAME_API UInteractionComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UInteractionComponent();

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Interaction")
    float InteractionRange;

    UFUNCTION(BlueprintCallable, Category = "Interaction")
    void TryInteract();

    UFUNCTION(BlueprintPure, Category = "Interaction")
    AActor* GetLookAtInteractable() const;

private:
    AActor* PerformInteractionTrace() const;
};
```

```cpp
// InteractionComponent.cpp
#include "InteractionComponent.h"
#include "InteractableInterface.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"

UInteractionComponent::UInteractionComponent()
{
    InteractionRange = 300.0f;
}

void UInteractionComponent::TryInteract()
{
    AActor* Target = PerformInteractionTrace();
    if (!IsValid(Target))
    {
        return;
    }

    if (Target->GetClass()->ImplementsInterface(UInteractable::StaticClass()))
    {
        bool bCanInteract = IInteractable::Execute_CanInteract(Target, GetOwner());
        if (bCanInteract)
        {
            IInteractable::Execute_Interact(Target, GetOwner());
        }
    }
}

AActor* UInteractionComponent::GetLookAtInteractable() const
{
    return PerformInteractionTrace();
}

AActor* UInteractionComponent::PerformInteractionTrace() const
{
    APawn* OwnerPawn = Cast<APawn>(GetOwner());
    if (!OwnerPawn)
    {
        return nullptr;
    }
    APlayerController* PC = Cast<APlayerController>(OwnerPawn->GetController());
    if (!PC)
    {
        return nullptr;
    }

    FVector CameraLocation;
    FRotator CameraRotation;
    PC->GetPlayerViewPoint(CameraLocation, CameraRotation);

    FVector TraceEnd = CameraLocation + CameraRotation.Vector() * InteractionRange;

    FHitResult Hit;
    FCollisionQueryParams Params;
    Params.AddIgnoredActor(GetOwner());

    if (GetWorld()->LineTraceSingleByChannel(Hit, CameraLocation, TraceEnd,
        ECC_Visibility, Params))
    {
        AActor* HitActor = Hit.GetActor();
        if (IsValid(HitActor) &&
            HitActor->GetClass()->ImplementsInterface(UInteractable::StaticClass()))
        {
            return HitActor;
        }
    }

    return nullptr;
}
```

---

## Audio Integration

### Sound Manager Pattern

```cpp
// Playing sounds in common scenarios
void AMyCharacter::PlayFootstepSound()
{
    if (FootstepSound)
    {
        UGameplayStatics::PlaySoundAtLocation(
            GetWorld(), FootstepSound, GetActorLocation(),
            1.0f,  // Volume
            FMath::RandRange(0.9f, 1.1f)  // Pitch variation
        );
    }
}

void AMyCharacter::PlayAttackSound()
{
    if (AttackSound)
    {
        // Attached sound follows the actor
        UGameplayStatics::SpawnSoundAttached(
            AttackSound, GetMesh(), NAME_None,
            FVector::ZeroVector, FRotator::ZeroRotator,
            EAttachLocation::SnapToTarget, true
        );
    }
}

// 2D sound (UI, music, not spatialized)
void AMyHUD::PlayButtonClickSound()
{
    if (ClickSound)
    {
        UGameplayStatics::PlaySound2D(GetWorld(), ClickSound, 0.5f);
    }
}

// Ambient sound component
AMyAmbientActor::AMyAmbientActor()
{
    AudioComponent = CreateDefaultSubobject<UAudioComponent>(TEXT("Audio"));
    AudioComponent->SetupAttachment(RootComponent);
    AudioComponent->bAutoActivate = true;
    AudioComponent->bOverrideAttenuation = true;
}
```

---

## UI/HUD Integration

### Creating HUD from C++

```cpp
// MyHUD.h
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "MyHUD.generated.h"

UCLASS()
class MYGAME_API AMyHUD : public AHUD
{
    GENERATED_BODY()

public:
    AMyHUD();

    UPROPERTY(EditDefaultsOnly, Category = "UI")
    TSubclassOf<UUserWidget> MainWidgetClass;

protected:
    virtual void BeginPlay() override;

    UPROPERTY()
    TObjectPtr<UUserWidget> MainWidget;
};
```

```cpp
// MyHUD.cpp
#include "MyHUD.h"
#include "Blueprint/UserWidget.h"

AMyHUD::AMyHUD()
{
}

void AMyHUD::BeginPlay()
{
    Super::BeginPlay();

    if (MainWidgetClass)
    {
        MainWidget = CreateWidget<UUserWidget>(GetOwningPlayerController(), MainWidgetClass);
        if (MainWidget)
        {
            MainWidget->AddToViewport();
        }
    }
}
```

### C++ Widget with Blueprint Support

```cpp
// HealthBarWidget.h
#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "HealthBarWidget.generated.h"

class UProgressBar;
class UTextBlock;

UCLASS()
class MYGAME_API UHealthBarWidget : public UUserWidget
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category = "Health")
    void UpdateHealth(float HealthPercent);

protected:
    UPROPERTY(meta = (BindWidget))
    TObjectPtr<UProgressBar> HealthBar;

    UPROPERTY(meta = (BindWidget))
    TObjectPtr<UTextBlock> HealthText;
};
```

```cpp
// HealthBarWidget.cpp
#include "HealthBarWidget.h"
#include "Components/ProgressBar.h"
#include "Components/TextBlock.h"

void UHealthBarWidget::UpdateHealth(float HealthPercent)
{
    if (HealthBar)
    {
        HealthBar->SetPercent(HealthPercent);
    }

    if (HealthText)
    {
        int32 DisplayPercent = FMath::RoundToInt(HealthPercent * 100.0f);
        HealthText->SetText(FText::FromString(
            FString::Printf(TEXT("%d%%"), DisplayPercent)));
    }
}
```

---

## Timer and Cooldown Patterns

### Ability Cooldown System

```cpp
// CooldownComponent.h
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CooldownComponent.generated.h"

UCLASS(ClassGroup = (Custom), meta = (BlueprintSpawnableComponent))
class MYGAME_API UCooldownComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category = "Cooldown")
    bool StartCooldown(FName AbilityName, float Duration);

    UFUNCTION(BlueprintPure, Category = "Cooldown")
    bool IsOnCooldown(FName AbilityName) const;

    UFUNCTION(BlueprintPure, Category = "Cooldown")
    float GetRemainingCooldown(FName AbilityName) const;

protected:
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
    TMap<FName, FTimerHandle> CooldownTimers;
    TMap<FName, float> CooldownEndTimes;

    void OnCooldownExpired(FName AbilityName);
};
```

```cpp
// CooldownComponent.cpp
#include "CooldownComponent.h"

bool UCooldownComponent::StartCooldown(FName AbilityName, float Duration)
{
    if (IsOnCooldown(AbilityName))
    {
        return false;
    }

    FTimerHandle& TimerHandle = CooldownTimers.FindOrAdd(AbilityName);
    FTimerDelegate Delegate;
    Delegate.BindUObject(this, &UCooldownComponent::OnCooldownExpired, AbilityName);

    GetWorld()->GetTimerManager().SetTimer(TimerHandle, Delegate, Duration, false);
    CooldownEndTimes.Add(AbilityName, GetWorld()->GetTimeSeconds() + Duration);

    return true;
}

bool UCooldownComponent::IsOnCooldown(FName AbilityName) const
{
    const FTimerHandle* Handle = CooldownTimers.Find(AbilityName);
    return Handle && GetWorld()->GetTimerManager().IsTimerActive(*Handle);
}

float UCooldownComponent::GetRemainingCooldown(FName AbilityName) const
{
    const FTimerHandle* Handle = CooldownTimers.Find(AbilityName);
    if (Handle)
    {
        return GetWorld()->GetTimerManager().GetTimerRemaining(*Handle);
    }
    return 0.0f;
}

void UCooldownComponent::OnCooldownExpired(FName AbilityName)
{
    CooldownTimers.Remove(AbilityName);
    CooldownEndTimes.Remove(AbilityName);
}

void UCooldownComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    for (auto& Pair : CooldownTimers)
    {
        GetWorld()->GetTimerManager().ClearTimer(Pair.Value);
    }
    CooldownTimers.Empty();
    CooldownEndTimes.Empty();

    Super::EndPlay(EndPlayReason);
}
```

---

## Save/Load System

### Simple Save Game

```cpp
// MySaveGame.h
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "MySaveGame.generated.h"

UCLASS()
class MYGAME_API UMySaveGame : public USaveGame
{
    GENERATED_BODY()

public:
    UPROPERTY(BlueprintReadWrite, Category = "Save")
    FString PlayerName;

    UPROPERTY(BlueprintReadWrite, Category = "Save")
    FVector PlayerLocation;

    UPROPERTY(BlueprintReadWrite, Category = "Save")
    int32 PlayerLevel;

    UPROPERTY(BlueprintReadWrite, Category = "Save")
    TArray<FName> UnlockedAbilities;

    UPROPERTY(BlueprintReadWrite, Category = "Save")
    TMap<FName, int32> InventoryData;
};
```

```cpp
// Save and Load usage
void AMyGameMode::SaveGame(const FString& SlotName)
{
    UMySaveGame* SaveGameInstance = Cast<UMySaveGame>(
        UGameplayStatics::CreateSaveGameObject(UMySaveGame::StaticClass()));

    if (!SaveGameInstance)
    {
        return;
    }

    // Populate save data
    if (APawn* PlayerPawn = UGameplayStatics::GetPlayerPawn(GetWorld(), 0))
    {
        SaveGameInstance->PlayerLocation = PlayerPawn->GetActorLocation();
    }

    SaveGameInstance->PlayerLevel = CurrentLevel;
    SaveGameInstance->PlayerName = CurrentPlayerName;

    // Async save (non-blocking)
    UGameplayStatics::AsyncSaveGameToSlot(
        SaveGameInstance, SlotName, 0,
        FAsyncSaveGameToSlotDelegate::CreateUObject(
            this, &AMyGameMode::OnSaveComplete));
}

void AMyGameMode::OnSaveComplete(const FString& SlotName, int32 UserIndex, bool bSuccess)
{
    if (bSuccess)
    {
        UE_LOG(LogTemp, Display, TEXT("Game saved to slot: %s"), *SlotName);
    }
}

void AMyGameMode::LoadGame(const FString& SlotName)
{
    if (!UGameplayStatics::DoesSaveGameExist(SlotName, 0))
    {
        return;
    }

    UMySaveGame* LoadedGame = Cast<UMySaveGame>(
        UGameplayStatics::LoadGameFromSlot(SlotName, 0));

    if (!LoadedGame)
    {
        return;
    }

    // Restore game state
    CurrentLevel = LoadedGame->PlayerLevel;
    CurrentPlayerName = LoadedGame->PlayerName;

    if (APawn* PlayerPawn = UGameplayStatics::GetPlayerPawn(GetWorld(), 0))
    {
        PlayerPawn->SetActorLocation(LoadedGame->PlayerLocation);
    }
}
```

---

## Damage System with Damage Types

### Custom Damage Type

```cpp
// MyDamageType.h
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/DamageType.h"
#include "MyDamageType.generated.h"

UCLASS()
class MYGAME_API UFireDamageType : public UDamageType
{
    GENERATED_BODY()

public:
    UFireDamageType();

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Damage")
    float BurnDuration;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Damage")
    float BurnDamagePerSecond;
};

// Applying typed damage
void AMyWeapon::ApplyFireDamage(AActor* Target)
{
    if (!IsValid(Target))
    {
        return;
    }

    UGameplayStatics::ApplyDamage(
        Target,
        BaseDamage,
        GetInstigatorController(),
        this,
        UFireDamageType::StaticClass()
    );
}

// Receiving typed damage
float AMyCharacter::TakeDamage(float DamageAmount, FDamageEvent const& DamageEvent,
    AController* EventInstigator, AActor* DamageCauser)
{
    float ActualDamage = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);

    // Check damage type
    if (DamageEvent.DamageTypeClass == UFireDamageType::StaticClass())
    {
        // Apply burn effect
        const UFireDamageType* FireDamage = Cast<UFireDamageType>(
            DamageEvent.DamageTypeClass->GetDefaultObject());
        if (FireDamage)
        {
            ApplyBurnEffect(FireDamage->BurnDuration, FireDamage->BurnDamagePerSecond);
        }
    }

    return ActualDamage;
}
```

---

## Pattern Summary

| Pattern | Key Classes | Best Practice |
|---------|------------|---------------|
| Health System | `UActorComponent`, delegates | Component-based, event-driven |
| Inventory | `UActorComponent`, `USTRUCT` | Replicated, stack-based |
| AI | `ACharacter`, state machine | State-based, timer for checks |
| Projectile | `AActor`, `UProjectileMovementComponent` | Pool for performance |
| Interaction | `UInterface`, line trace | Interface-based, decoupled |
| Audio | `UGameplayStatics`, `UAudioComponent` | Spatial for 3D, 2D for UI |
| UI/HUD | `UUserWidget`, `AHUD` | C++ logic, Blueprint layout |
| Cooldowns | Timers, `TMap` | Timer-based, clean up in EndPlay |
| Save/Load | `USaveGame` | Async save, validate on load |
| Damage | `UDamageType`, `TakeDamage` | Type-based, polymorphic |

---

*These examples provide starting points for common game systems. Adapt to your project's specific requirements.*
