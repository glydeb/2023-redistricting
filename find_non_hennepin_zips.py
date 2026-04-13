import csv
import subprocess
import re
import sys

def main():
    tsv_path = '/Users/gdb/git/hennepin-county-data/Zip_Codes/mn_zip_city_county_table.tsv'
    
    # Parse the TSV and map zip codes to their cities and counties (excluding Hennepin)
    zip_to_non_hennepin_counties = {}
    
    try:
        with open(tsv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter='\t')
            for row in reader:
                city = row.get('City', '').strip()
                county = row.get('County', '').strip()
                zips_str = row.get('ZIP Code(s)', '')
                
                # Extract all 5 digit zip codes
                zips = re.findall(r'\b\d{5}\b', zips_str)
                
                if county.lower() != 'hennepin':
                    for z in zips:
                        if z not in zip_to_non_hennepin_counties:
                            zip_to_non_hennepin_counties[z] = set()
                        zip_to_non_hennepin_counties[z].add((city, county))
    except FileNotFoundError:
        print(f"Could not find TSV file at {tsv_path}")
        return

    # Run the previous script to get the area overlapping percentages
    script_path = '/Users/gdb/git/hennepin-county-data/2023-redistricting/district_zipcodes.py'
    python_exec = '/Users/gdb/git/hennepin-county-data/2023-redistricting/venv/bin/python3'
    
    print("Running background overlap calculations to find districts and zips...\n")
    try:
        output = subprocess.check_output([python_exec, script_path], text=True)
    except subprocess.CalledProcessError as e:
        print("Error running script:", e)
        return
        
    current_district = None
    results = [] 
    
    # Parse the text output of the previous script
    for line in output.split('\n'):
        line = line.strip()
        if line.startswith('District '):
            current_district = line.replace('District ', '').replace(':', '').strip()
        elif line.startswith('- Zip '):
            # Example: '- Zip 55359: 25.48%'
            parts = line.split(':')
            z = parts[0].replace('- Zip ', '').strip()
            pct_str = parts[1].replace('%', '').strip()
            pct = float(pct_str)
            
            # Greater than or equal to 5%
            if pct >= 5.0:
                if z in zip_to_non_hennepin_counties:
                    results.append({
                        'district': current_district,
                        'zip': z,
                        'pct': pct,
                        'locations': list(zip_to_non_hennepin_counties[z])
                    })

    if not results:
        print("No zip codes (representing >= 5% of a district) were found listed in counties other than Hennepin.")
    else:
        print("==========================================================================")
        print("Zip Codes >= 5% of a Hennepin District ALSO belonging to non-Hennepin:")
        print("==========================================================================\n")
        for r in results:
            dist = r['district']
            z = r['zip']
            pct = r['pct']
            locs = r['locations']
            
            loc_strs = [f"{city} ({county} County)" for city, county in locs]
            print(f"District {dist} | Zip Code {z} ({pct:.2f}% of district area)")
            print(f"  --> Listed in TSV as: {', '.join(loc_strs)}\n")

if __name__ == '__main__':
    main()
