#include <iostream>
#include <string>

typedef int myInteger;

class Dog {
private:
    std::string name;
    int age;

public:
    // Constructor
    Dog(std::string dogName, int dogAge) : name(dogName), age(dogAge) {}

    // Member functions
    void bark() {
        std::cout << "Woof! My name is " << name << " and I am " << age << " years old." << std::endl;
    }

    int getAge() const {
        return age;
    }

    void setAge(int newAge) {
        age = newAge;
    }
};

int main() {
    // Create an object of the Dog class
    Dog myDog("Buddy", 3);

    // Call member functions
    myDog.bark(); // Output: Woof! My name is Buddy and I am 3 years old.

    // Access and modify data using member functions
    std::cout << "My dog's age is: " << myDog.getAge() << std::endl; // Output: My dog's age is: 3

    myDog.setAge(4);
    std::cout << "My dog's new age is: " << myDog.getAge() << std::endl; // Output: My dog's new age is: 4
    
    return 0;
}
