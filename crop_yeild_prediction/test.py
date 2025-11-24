import subprocess

project_path = "projects/crop-yeild-prediction-469409/assets/"

def get_assets(path):
    try:
        result = subprocess.check_output(["earthengine", "ls", path])
        assets = result.decode().splitlines()
        return [a.strip() for a in assets if a.strip()]
    except subprocess.CalledProcessError as e:
        print("Error listing assets:", e)
        return []

if __name__ == "__main__":
    district_assets = get_assets(project_path)

    print("Total districts found:", len(district_assets))
    print("First few assets:", district_assets[:10])

    with open("district_assets.txt", "w") as f:
        for asset in district_assets:
            f.write(asset + "\n")

    print("✅ Asset list saved to district_assets.txt")
