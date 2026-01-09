print("Hello! Welcome to your Python ticket program!")

while True:
    try:
        num_people = int(input("How many people will enter? "))
        if num_people > 0:
            break
        else:
            print("Please enter a number greater than 0.")
    except ValueError:
        print("Please enter a valid number!")

destination_prices = {
    "Cape Town": 200,
    "Johannesburg": 150,
    "Durban": 120,
    "Pretoria": 100
}

names = []
ages = []
categories = []
prices = []
home_cities = []
dest_cities = []

for i in range(num_people):
    print(f"\n--- Person {i+1} ---")

    name = input("What is your name? ")
    print(f"Nice to meet you, {name}!")

    while True:
        try:
            age = int(input("How old are you? "))
            if age >= 0:
                break
            else:
                print("Age cannot be negative. Please enter a valid age.")
        except ValueError:
            print("Please enter a valid number for age!")

    home_city = input("Which city do you live in? ")
    dest_city = input("Which city are you going to? ")

    if age < 13:
        category = "child"
        price = 50
    elif age < 18:
        category = "teenager"
        price = 75
    elif age < 65:
        category = "adult"
        price = 100
    else:
        category = "senior"
        price = 80

    destination_price = destination_prices.get(dest_city, 180)
    price += destination_price

    names.append(name)
    ages.append(age)
    categories.append(category)
    prices.append(price)
    home_cities.append(home_city)
    dest_cities.append(dest_city)

    if age < 18:
        print("You are still very young!")
    else:
        print("You have some life experience!")

    print(f"You are a {category}, and your ticket price is {price}.")
    print(f"Home city: {home_city}")
    print(f"Destination city: {dest_city}")

print("\n--- Summary of all travelers ---")
for i in range(num_people):
    print(
        f"{i+1}. {names[i]} | Age: {ages[i]} | "
        f"{home_cities[i]} → {dest_cities[i]} | "
        f"Category: {categories[i]} | Price: {prices[i]}"
    )

print("\nThank you all and enjoy your travels!")
