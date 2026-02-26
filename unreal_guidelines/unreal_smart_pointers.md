# Unreal Engine Smart Pointers Reference

A comprehensive guide to Unreal Engine's smart pointer types and their C++ standard library equivalents.

---

## Overview

Unreal Engine provides its own smart pointer implementation designed to work seamlessly with the engine's architecture. These smart pointers are **not compatible with UObject-derived classes**, which use Unreal's garbage collection system instead.

---

## Smart Pointer Types

### **TSharedPtr<T>**

**Description:**
- Reference-counted smart pointer for shared ownership
- Multiple pointers can own the same object
- Thread-safe atomic reference counting
- Automatically deletes the object when the last reference is destroyed
- Can be null

**Standard Library Equivalent:** `std::shared_ptr<T>`

**Use Cases:**
- Sharing ownership of non-UObject instances
- Slate UI widgets
- Shared resources and managers

**Example:**
```cpp
TSharedPtr<FMyClass> MyPtr = MakeShared<FMyClass>();
TSharedPtr<FMyClass> MyPtr2 = MyPtr; // Both share ownership
```

---

### **TSharedRef<T>**

**Description:**
- Reference-counted smart pointer that **cannot be null**
- Must always point to a valid object
- Provides compile-time guarantee of validity
- Slightly more efficient than TSharedPtr (no null checks)
- Thread-safe reference counting

**Standard Library Equivalent:** No direct equivalent (closest is `std::shared_ptr<T>` with guaranteed non-null semantics)

**Use Cases:**
- When you need guaranteed non-null references
- Slate widget construction
- API contracts that require valid objects

**Example:**
```cpp
TSharedRef<FMyClass> MyRef = MakeShared<FMyClass>();
// MyRef = nullptr; // Compile error - cannot be null
```

---

### **TWeakPtr<T>**

**Description:**
- Non-owning weak reference to an object managed by TSharedPtr/TSharedRef
- Does not affect the reference count
- Can detect if the referenced object has been destroyed
- Must be converted to TSharedPtr via `Pin()` to access the object
- Thread-safe

**Standard Library Equivalent:** `std::weak_ptr<T>`

**Use Cases:**
- Breaking circular references
- Observer patterns
- Caching without preventing deletion
- Delegates and callbacks

**Example:**
```cpp
TSharedPtr<FMyClass> SharedPtr = MakeShared<FMyClass>();
TWeakPtr<FMyClass> WeakPtr = SharedPtr;

// Later, check if still valid
if (TSharedPtr<FMyClass> PinnedPtr = WeakPtr.Pin())
{
    // Object is still alive, use PinnedPtr
}
else
{
    // Object has been destroyed
}
```

---

### **TUniquePtr<T>**

**Description:**
- Exclusive ownership smart pointer
- Only one pointer can own the object at a time
- Cannot be copied, only moved
- Automatically deletes the object when it goes out of scope
- Minimal overhead (no reference counting)

**Standard Library Equivalent:** `std::unique_ptr<T>`

**Use Cases:**
- Exclusive ownership of resources
- RAII (Resource Acquisition Is Initialization)
- Factory functions returning owned objects
- Pimpl idiom

**Example:**
```cpp
TUniquePtr<FMyClass> UniquePtr = MakeUnique<FMyClass>();
TUniquePtr<FMyClass> UniquePtr2 = MoveTemp(UniquePtr); // Transfer ownership
// UniquePtr is now null
```

---

### **TSharedFromThis<T>**

**Description:**
- Base class that allows an object to create TSharedPtr/TSharedRef to itself
- Must inherit from `TSharedFromThis<T>`
- Enables safe `this` pointer sharing
- Prevents creating multiple independent reference counts for the same object

**Standard Library Equivalent:** `std::enable_shared_from_this<T>`

**Use Cases:**
- When a class needs to pass shared ownership of itself
- Registering callbacks that need to keep the object alive
- Async operations that reference the owning object

**Example:**
```cpp
class FMyClass : public TSharedFromThis<FMyClass>
{
public:
    void RegisterCallback()
    {
        TSharedRef<FMyClass> ThisRef = AsShared();
        // Use ThisRef to register callback
    }
};

TSharedRef<FMyClass> MyObject = MakeShared<FMyClass>();
MyObject->RegisterCallback();
```

---

## Additional Smart Pointer Utilities

### **MakeShared<T>(...)**

**Description:**
- Factory function to create TSharedPtr with optimal memory allocation
- Allocates object and control block in a single allocation
- More efficient than using `new` with TSharedPtr constructor

**Example:**
```cpp
TSharedPtr<FMyClass> Ptr = MakeShared<FMyClass>(Arg1, Arg2);
```

---

### **MakeShareable(T*)**

**Description:**
- Wraps an existing raw pointer in a TSharedPtr
- Takes ownership of the pointer
- Use when you have a raw pointer that needs to be managed

**Example:**
```cpp
FMyClass* RawPtr = new FMyClass();
TSharedPtr<FMyClass> SharedPtr = MakeShareable(RawPtr);
```

---

### **MakeUnique<T>(...)**

**Description:**
- Factory function to create TUniquePtr
- Equivalent to std::make_unique

**Example:**
```cpp
TUniquePtr<FMyClass> Ptr = MakeUnique<FMyClass>(Arg1, Arg2);
```

---

## Comparison Table

| Unreal Type | Std Library Equivalent | Nullable | Copyable | Thread-Safe | Use Case |
|-------------|------------------------|----------|----------|-------------|----------|
| `TSharedPtr<T>` | `std::shared_ptr<T>` | Yes | Yes | Yes | Shared ownership |
| `TSharedRef<T>` | *(none)* | No | Yes | Yes | Non-null shared ownership |
| `TWeakPtr<T>` | `std::weak_ptr<T>` | Yes | Yes | Yes | Non-owning reference |
| `TUniquePtr<T>` | `std::unique_ptr<T>` | Yes | No (move only) | N/A | Exclusive ownership |
| `TSharedFromThis<T>` | `std::enable_shared_from_this<T>` | N/A | N/A | N/A | Self-referencing |

---

## Important Considerations

### **Do NOT Use with UObjects**
- UObject-derived classes use Unreal's garbage collection system
- Use raw pointers with `UPROPERTY()` macro for UObjects
- Smart pointers are for **non-UObject C++ classes only**
- In UE5, prefer `TObjectPtr<T>` for UPROPERTY UObject members

❌ **WRONG:**
```cpp
TSharedPtr<UMyObject> Obj;  // COMPILE ERROR: UObject with TSharedPtr
TUniquePtr<AMyActor> Actor;  // WRONG: AActor is UObject-derived
```

✅ **CORRECT:**
```cpp
UPROPERTY()
TObjectPtr<UMyObject> Obj;  // UE5: TObjectPtr for UPROPERTY

UPROPERTY()
UMyObject* Obj;  // UE4/5: Raw pointer with UPROPERTY

TSharedPtr<FMyPlainClass> Ptr;  // Non-UObject: Smart pointer OK
```

### **Thread Safety**
- Reference counting operations are atomic and thread-safe
- The pointed-to object itself is **not** automatically thread-safe
- You must still synchronize access to the object's data

### **Performance**
- TSharedPtr/TSharedRef have overhead from reference counting
- TUniquePtr has minimal overhead (similar to raw pointer)
- TWeakPtr has additional overhead when pinning

### **Circular References**
- TSharedPtr can create circular references that prevent deletion
- Use TWeakPtr to break cycles
- Common in parent-child relationships

---

## Best Practices

1. **Prefer TUniquePtr** when exclusive ownership is sufficient
2. **Use TSharedRef** when you can guarantee non-null semantics
3. **Use TWeakPtr** for observers and to break circular references
4. **Use MakeShared** instead of `new` for better performance
5. **Never use smart pointers with UObjects** - use UPROPERTY instead
6. **Inherit from TSharedFromThis** when a class needs to share itself

---

## Code Examples

### Factory Pattern with TUniquePtr
```cpp
class FWidgetFactory
{
public:
    static TUniquePtr<FWidget> CreateWidget(EWidgetType Type)
    {
        switch (Type)
        {
            case EWidgetType::Button:
                return MakeUnique<FButtonWidget>();
            case EWidgetType::Slider:
                return MakeUnique<FSliderWidget>();
            default:
                return nullptr;
        }
    }
};
```

### Observer Pattern with TWeakPtr
```cpp
class FSubject
{
    TArray<TWeakPtr<IObserver>> Observers;
    
public:
    void AddObserver(TSharedPtr<IObserver> Observer)
    {
        Observers.Add(Observer);
    }
    
    void NotifyObservers()
    {
        for (auto It = Observers.CreateIterator(); It; ++It)
        {
            if (TSharedPtr<IObserver> Observer = It->Pin())
            {
                Observer->OnNotify();
            }
            else
            {
                // Observer was destroyed, remove it
                It.RemoveCurrent();
            }
        }
    }
};
```

### Shared Ownership with TSharedPtr
```cpp
class FResourceManager
{
    TMap<FString, TSharedPtr<FResource>> Resources;
    
public:
    TSharedPtr<FResource> GetResource(const FString& Name)
    {
        if (TSharedPtr<FResource>* Found = Resources.Find(Name))
        {
            return *Found;
        }
        
        TSharedPtr<FResource> NewResource = MakeShared<FResource>(Name);
        Resources.Add(Name, NewResource);
        return NewResource;
    }
};
```

---

## UObject-Specific Pointer Types

### **TWeakObjectPtr<T> (For UObjects)**

Unreal provides `TWeakObjectPtr<T>` for non-owning references to UObjects (not the same as `TWeakPtr`):

```cpp
TWeakObjectPtr<AActor> WeakActor;

void CacheTarget(AActor* Actor)
{
    WeakActor = Actor;  // Non-owning reference
}

void UseTarget()
{
    if (WeakActor.IsValid())
    {
        WeakActor->DoSomething();  // Safe: validity checked
    }
}
```

| Smart Pointer | For UObjects? | For Non-UObjects? |
|--------------|---------------|-------------------|
| `TSharedPtr<T>` | No | Yes |
| `TWeakPtr<T>` | No | Yes |
| `TUniquePtr<T>` | No | Yes |
| `TObjectPtr<T>` | Yes (UPROPERTY) | No |
| `TWeakObjectPtr<T>` | Yes (non-owning) | No |

---

## References

- [Unreal Engine Documentation: Smart Pointers](https://dev.epicgames.com/documentation/en-us/unreal-engine/smart-pointers-in-unreal-engine)
- [Unreal Engine Source: SharedPointer.h](https://github.com/EpicGames/UnrealEngine)
