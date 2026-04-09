import sys
if len(sys.argv)==2:
    print("Usage: python email_generator.py'Full Name and Last name'")
    sys.exit()

full_name = " ".join(sys.arg[1:])
print(full_name)  

email=full_name.lower().replace("",".")+"@company.com"
print("\n---Your Profile ---")
print("Full Name:",full-name+last_name)
print("Generated Email:",email)
