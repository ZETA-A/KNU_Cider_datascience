INDUSTRY_COLUMNS = {
    'A': 'agriculture_forestry_fishing_count',
    'B': 'mining_count',
    'C': 'manufacturing_count',
    'D': 'electricity_gas_steam_count',
    'E': 'water_waste_recycling_count',
    'F': 'construction_count',
    'G': 'wholesale_retail_count',
    'H': 'transport_storage_count',
    'I': 'accommodation_food_count',
    'J': 'information_communication_count',
    'K': 'finance_insurance_count',
    'L': 'real_estate_count',
    'M': 'professional_scientific_technical_count',
    'N': 'business_support_rental_count',
    'O': 'public_administration_count',
    'P': 'education_count',
    'Q': 'health_social_work_count',
    'R': 'arts_sports_recreation_count',
    'S': 'other_services_count',
}

COUNT_COLUMNS = ['business_establishment_count', *INDUSTRY_COLUMNS.values()]
