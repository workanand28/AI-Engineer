# character_name = "John"
# character_age = 25
# print(f"Hello, {character_name}! You are {character_age} years old.")


# phrase = "Hello, World!"
# print(phrase.lower())  # Output: hello, world!
# print(len(phrase))  # Output: 13
# print(phrase[0])  # Output: 13

# name= input("Enter your name: ")
# age= input("Enter your age: ")
# print(f"Hello, {name}! You are {age} years old.")

# a = int(input("Enter a number: "))
# b = int(input("Enter another number: "))
# print(f"The sum of {a} and {b} is {a + b}.")

#List

# friends = ["Alice", "Bob", "Charlie"]
# lucky_numbers = [4, 8, 15, 16, 23, 42]
# friends.append("David")
# friends.remove("Bob")
# friends.insert(1, "Eve")
# friends.sort()
# friends.reverse()
# for friend in friends:
#     print(friend)
# friends.extend(lucky_numbers)
# print(friends[0])  # Output: Alice
# print(friends[1:3])  # Output: ['Bob', 'Charlie']
# print(friends)  # Output: ['Alice', 'Bob', 'Charlie'] 

#Tuple

# coordinates = (4, 5) # - it is immutable
# coordinates1 = [(4, 5), (6, 7), (8, 9)] # - it is immutable
# print(coordinates[0])  # Output: 4
# print(coordinates1[0])  # Output: (4, 5)

#functions

# def greet(name):
#     print("Hello, {name}!")

# greet("Alice")  # Output: Hello, Alice!


# def cube(num):
#    return num*num*num

# print(cube(3))  # Output: 27

#if statements

# age = 18
# if age >= 18:
#     print("You are an adult.")
# else:
#     print("You are a minor.")

# def max_num(num1, num2, num3):
#     if num1 >= num2 and num1 >= num3:
#         return num1
#     elif num2 >= num1 and num2 >= num3:
#         return num2
#     else:
#         return num3

# print(max_num(3, 7, 5))  # Output: 7


#Dictionaries

# monthConversions = {
#     "Jan": "January",
#     "Feb": "February",
#     "Mar": "March",
#     "Apr": "April",
#     "May": "May",
#     "Jun": "June",
#     "Jul": "July",
#     "Aug": "August",
#     "Sep": "September",
#     "Oct": "October",
#     "Nov": "November",
#     "Dec": "December"
# }

# print(monthConversions["Nov"])  # Output: November

# While loops

# i = 1
# while i <= 5:
#     print(i)
#     i += 1

# For loops

# for letter in "Hello":
#     print(letter)

# for index in range(5):
#     print(index)


# Exponential function

# def raise_to_power(base, exp):
#     result = 1
#     for i in range(exp):
#         result *= base
#     return result

# print(raise_to_power(2, 3))  # Output: 8


# 2D Lists and Nested Loops

# number_grid = [
#     [1, 2, 3],
#     [4, 5, 6],
#     [7, 8, 9],
#     [0]
# ]

# for row in number_grid:
#     for col in row:
#         print(col)


# Try / Except

# try:
#     number = int(input("Enter a number: "))
#     print(number)
# except:
#     print("Invalid Input")

# try: 
#     answer = 10/0
#     number = int(input("Enter a number:"))
#     print(number)
# except ZeroDivisionError as err:
#     print(err)
# except ValueError:
#     print("invalid input")



# Reading files

employee_file = open("pydantic_example.py", "r")

print(employee_file.readlines())

employee_file.close()