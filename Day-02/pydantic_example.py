
# Pydantic is a data validation and settings management library for Python, 
# based on Python type annotations. It allows you to define data models 
# with type hints and automatically validates the data against those models. 
# Pydantic is commonly used in web development, especially with frameworks like FastAPI, 
#  to ensure that incoming request data adheres to the expected structure and types.

# it is basically used for data validation and type validation


# 1\. **Define a Pydantic model** that represents the ideal schema of the data.

# - This includes the expected fields, their types, and any validation constraints (e.g., `gt=0` for positive numbers).

# 2\. **Instantiate the model with raw input data** (usually a dictionary or JSON-like structure).

# - Pydantic will automatically **validate** the data and **coerce** it into the correct Python types (if possible).
# - If the data doesn't meet the model's requirements, Pydantic raises a `ValidationError`.

# 3\. **Pass the validated model object** to functions or use it throughout your codebase.

# - This ensures that every part of your program works with **clean, type-safe, and logically valid data**.



from pydantic import BaseModel, Field
from typing import List, Dict, Optional

class Patient(BaseModel):
    name: str
    age: int = Field(gt=0, lt=120, description="Age must be between 1 and 120")
    weight: float
    married: Optional[bool] = None
    allergies : List[str]
    contact_details: Dict[str, str]


def insert_patient_data(patient: Patient):

    print(f"Patient Name: {patient.name}")
    print(f"Patient Age: {patient.age}")
    print("Patient data inserted successfully.")


patient_info = {
        "name": "John Doe",
        "age": 30,
        "weight": 75.2,
        "married": True,
        "allergies": ['Pollen', 'Dust'],
        "contact_details": {
            "email": "abc@gmail.com",
            "mob" : "32045666465"
        }
    }

patient1 = Patient(**patient_info)

insert_patient_data(patient1)