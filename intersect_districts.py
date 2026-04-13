import geopandas as gpd

def main():
    # Load the files
    # The prompt asked to use files in /Users/glyde/git/hennepin-county-data/legislative_districts
    # But since the user is gdb in the workspace mappings, we use the correct path we found
    districts_path = '/Users/gdb/git/hennepin-county-data/legislative_districts/2012_house.geojson'
    hennepin_path = '/Users/gdb/git/hennepin-county-data/legislative_districts/Hennepin_County_Boundary.geojson'
    
    districts = gpd.read_file(districts_path)
    hennepin = gpd.read_file(hennepin_path)

    # Project to a local coordinate reference system to accurately calculate area.
    # EPSG:26915 is NAD83 / UTM zone 15N, appropriate for Minnesota.
    districts = districts.to_crs(epsg=26915)
    hennepin = hennepin.to_crs(epsg=26915)

    # Get Hennepin boundary as a single geometry
    hennepin_geom = hennepin.geometry.unary_union

    results = []
    
    # From earlier inspection we know 'district' is the key
    district_col = 'district'
    if district_col not in districts.columns:
        district_col = [c for c in districts.columns if 'dist' in c.lower()][0]

    for idx, row in districts.iterrows():
        district_geom = row.geometry
        if district_geom.intersects(hennepin_geom):
            intersection = district_geom.intersection(hennepin_geom)
            overlap_area = intersection.area
            district_area = district_geom.area
            percentage = (overlap_area / district_area) * 100
            
            # Only include if more than 0.01% overlap (avoids floating point/border artifacts)
            if percentage > 0.01:
                results.append({
                    'district': row[district_col],
                    'percentage': percentage
                })

    print(f"{'District':<10} {'% in Hennepin':<15}")
    print("-" * 25)
    # Sort results by district. Districts are strings like '43A', '43B' etc.
    for r in sorted(results, key=lambda x: str(x['district'])):
        print(f"{r['district']:<10} {r['percentage']:.2f}%")

if __name__ == '__main__':
    main()
