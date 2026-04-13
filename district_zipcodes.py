import geopandas as gpd

def main():
    # File paths
    districts_path = '/Users/gdb/git/hennepin-county-data/legislative_districts/2012_house.geojson'
    hennepin_path = '/Users/gdb/git/hennepin-county-data/legislative_districts/Hennepin_County_Boundary.geojson'
    zipcodes_path = '/Users/gdb/git/hennepin-county-data/Zip_Codes/Zip_Codes.geojson'
    
    districts = gpd.read_file(districts_path)
    hennepin = gpd.read_file(hennepin_path)
    zips = gpd.read_file(zipcodes_path)

    # Project to standard local CRS (EPSG:26915, UTM Zone 15N for MN)
    districts = districts.to_crs(epsg=26915)
    hennepin = hennepin.to_crs(epsg=26915)
    zips = zips.to_crs(epsg=26915)

    districts.geometry = districts.geometry.buffer(0)
    hennepin.geometry = hennepin.geometry.buffer(0)
    zips.geometry = zips.geometry.buffer(0)

    # Note: unary_union is deprecated, use union_all() if available, otherwise fallback
    try:
        hennepin_geom = getattr(hennepin.geometry, 'union_all')()
    except AttributeError:
        hennepin_geom = hennepin.geometry.unary_union

    district_col = 'district'
    if district_col not in districts.columns:
        district_col = [c for c in districts.columns if 'dist' in c.lower()][0]

    hennepin_districts = []
    
    # 1. Identify districts > 99% in Hennepin County
    for idx, row in districts.iterrows():
        district_geom = row.geometry
        if district_geom.intersects(hennepin_geom):
            intersection = district_geom.intersection(hennepin_geom)
            overlap_area = intersection.area
            district_area = district_geom.area
            percentage = (overlap_area / district_area) * 100
            
            if percentage > 99.0:
                hennepin_districts.append({
                    'district': row[district_col],
                    'geometry': district_geom,
                    'area': district_area
                })

    # Sort the identified districts
    hennepin_districts = sorted(hennepin_districts, key=lambda x: str(x['district']))
    
    # 2. For each identified district, calculate zip code breakdown
    for dist in hennepin_districts:
        dist_name = dist['district']
        dist_geom = dist['geometry']
        dist_area = dist['area']
        
        print(f"District {dist_name}:")
        
        zip_overlaps = []
        
        # Subset zip codes to only those that intersect this district
        intersecting_zips = zips[zips.intersects(dist_geom)]
        
        for z_idx, z_row in intersecting_zips.iterrows():
            z_geom = z_row.geometry
            zip_name = z_row['NAME_TXT']
            
            z_intersection = dist_geom.intersection(z_geom)
            z_overlap_area = z_intersection.area
            z_pct = (z_overlap_area / dist_area) * 100
            
            # Only report if > 0.01% overlap
            if z_pct > 0.01:
                zip_overlaps.append({'zip': zip_name, 'pct': z_pct})
                
        # Sort by overlap percentage descending
        zip_overlaps = sorted(zip_overlaps, key=lambda x: x['pct'], reverse=True)
        
        total_accounted = 0
        for zo in zip_overlaps:
            print(f"  - Zip {zo['zip']}: {zo['pct']:.2f}%")
            total_accounted += zo['pct']
            
        print(f"  (Total accounted for: {total_accounted:.2f}%)\n")

if __name__ == '__main__':
    main()
