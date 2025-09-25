#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import re
from config import CSV_FILENAME

class DataCleaner:
    def __init__(self, csv_file=CSV_FILENAME):
        self.csv_file = csv_file
        self.df = None
        self.df_cleaned = None
        
    def load_data(self):
        try:
            self.df = pd.read_csv(self.csv_file, encoding='utf-8-sig')
            print(f"Loaded {len(self.df)} records from {self.csv_file}")
            return True
        except Exception as e:
            print(f"Error loading data: {e}")
            return False
    
    def analyze_missing_values(self):
        print("\n=== MISSING VALUES ANALYSIS ===")
        missing_count = self.df.isnull().sum()
        missing_percent = (missing_count / len(self.df)) * 100
        
        missing_df = pd.DataFrame({
            'Column': missing_count.index,
            'Missing Count': missing_count.values,
            'Missing Percentage': missing_percent.values
        })
        missing_df = missing_df[missing_df['Missing Count'] > 0].sort_values('Missing Count', ascending=False)
        
        if len(missing_df) > 0:
            print(missing_df.to_string(index=False))
        else:
            print("No missing values found!")
        
        return missing_df
    
    def handle_missing_values(self):
        print("\n=== HANDLING MISSING VALUES ===")
        self.df_cleaned = self.df.copy()
        
        for column in self.df_cleaned.columns:
            missing_count = self.df_cleaned[column].isnull().sum()
            if missing_count > 0:
                print(f"Processing column '{column}': {missing_count} missing values")
                
                if column == 'price':
                    self.df_cleaned = self.df_cleaned.dropna(subset=[column])
                    print(f"Removed rows without {column}")
                elif column in ['location', 'project_name']:
                    self.df_cleaned[column].fillna('Unknown', inplace=True)
                    print(f"Filled with 'Unknown'")
                else:
                    self.df_cleaned[column].fillna('', inplace=True)
                    print(f"Filled with empty string")
        
        print(f"After cleaning: {len(self.df_cleaned)} records remaining")
        return self.df_cleaned
    
    def extract_numeric_values(self):
        print("\n=== EXTRACTING NUMERIC VALUES (PRICE PER M2) ===")
        if 'area' in self.df_cleaned.columns:
            self.df_cleaned['area_numeric'] = self.df_cleaned['area'].apply(self._extract_area)
            print("Extracted numeric areas")
        if 'price' in self.df_cleaned.columns:
            self.df_cleaned['price_per_m2'] = self.df_cleaned.apply(
                lambda row: self._extract_price_per_m2(row['price'], row.get('area_numeric', np.nan)), 
                axis=1
            )
            print("Extracted price per m2 (all normalized to million/m2)")
        
        for col in ['bedrooms', 'bathrooms']:
            if col in self.df_cleaned.columns:
                self.df_cleaned[f'{col}_numeric'] = pd.to_numeric(self.df_cleaned[col], errors='coerce')
                print(f"Converted {col} to numeric")
    
    def _extract_price_per_m2(self, price_str, area_value):
        
        if pd.isna(price_str) or price_str == '' or pd.isna(area_value) or area_value <= 0:
            return np.nan
        
        try:
            price_str = str(price_str).lower().strip()
            numbers = re.findall(r'[\d,\.]+', price_str)
            if not numbers:
                return np.nan
            
            price_num = float(numbers[0].replace(',', '.'))
            
           
            if '/m2' in price_str or '/m²' in price_str or '/m' in price_str:
                if 'tỷ' in price_str or 'ty' in price_str:
                    return price_num * 1000 
                elif 'triệu' in price_str or 'trieu' in price_str:
                    return price_num  
                else:
                    return price_num  
            else:
                if 'tỷ' in price_str or 'ty' in price_str:
                    total_million = price_num * 1000  
                    return total_million / area_value  
                elif 'triệu' in price_str or 'trieu' in price_str:
                    return price_num / area_value  
                else:
                    return price_num / area_value  
                    
        except Exception as e:
            print(f"Error processing price '{price_str}': {e}")
            return np.nan
    
    def _extract_area(self, area_str):
        if pd.isna(area_str) or area_str == '':
            return np.nan
        
        try:
            numbers = re.findall(r'[\d,\.]+', str(area_str))
            if numbers:
                return float(numbers[0].replace(',', '.'))
            return np.nan
        except:
            return np.nan
    
    def detect_outliers_iqr(self, column):
        if column not in self.df_cleaned.columns:
            return None
        
        data = self.df_cleaned[column].dropna()
        if len(data) == 0:
            return None
        
        Q1 = data.quantile(0.25)
        Q3 = data.quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        outliers = data[(data < lower_bound) | (data > upper_bound)]
        
        return {
            'column': column,
            'Q1': Q1,
            'Q3': Q3,
            'IQR': IQR,
            'lower_bound': lower_bound,
            'upper_bound': upper_bound,
            'outliers_count': len(outliers),
            'outliers_percentage': (len(outliers) / len(data)) * 100
        }
    
    def handle_outliers(self, method='cap'):
        print("\n=== HANDLING OUTLIERS ===")
        
        numeric_columns = ['price_per_m2', 'area_numeric', 'bedrooms_numeric', 'bathrooms_numeric']
        
        for column in numeric_columns:
            if column in self.df_cleaned.columns:
                outlier_info = self.detect_outliers_iqr(column)
                
                if outlier_info and outlier_info['outliers_count'] > 0:
                    print(f"Column '{column}':")
                    print(f"   Outliers: {outlier_info['outliers_count']} ({outlier_info['outliers_percentage']:.2f}%)")
                    print(f"   Range: [{outlier_info['lower_bound']:.2f}, {outlier_info['upper_bound']:.2f}]")
                    
                    if method == 'cap':
                        self.df_cleaned.loc[self.df_cleaned[column] < outlier_info['lower_bound'], column] = outlier_info['lower_bound']
                        self.df_cleaned.loc[self.df_cleaned[column] > outlier_info['upper_bound'], column] = outlier_info['upper_bound']
                        print(f"Capped outliers to bounds")
                    
                    elif method == 'remove':
                        initial_count = len(self.df_cleaned)
                        self.df_cleaned = self.df_cleaned[
                            (self.df_cleaned[column] >= outlier_info['lower_bound']) & 
                            (self.df_cleaned[column] <= outlier_info['upper_bound'])
                        ]
                        removed_count = initial_count - len(self.df_cleaned)
                        print(f"Removed {removed_count} outlier rows")
                else:
                    print(f"No outliers in '{column}'")
    
    def create_boxplots(self):
        print("\n=== CREATING BOXPLOTS ===")
        
        numeric_columns = ['price_per_m2', 'area_numeric', 'bedrooms_numeric', 'bathrooms_numeric']
        available_columns = [col for col in numeric_columns if col in self.df_cleaned.columns]
        
        if not available_columns:
            print("No numeric columns available for plotting")
            return
        
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        axes = axes.flatten()
        
        for i, column in enumerate(available_columns[:4]):
            if i < len(axes):
                data = self.df_cleaned[column].dropna()
                if len(data) > 0:
                    axes[i].boxplot(data)
                    axes[i].set_title(f'Boxplot of {column}')
                    axes[i].set_ylabel('Value')
                    
                    outlier_info = self.detect_outliers_iqr(column)
                    if outlier_info:
                        axes[i].text(0.02, 0.98, f"Outliers: {outlier_info['outliers_count']}", 
                                   transform=axes[i].transAxes, verticalalignment='top')
        
        for i in range(len(available_columns), len(axes)):
            axes[i].set_visible(False)
        
        plt.tight_layout()
        plt.savefig('outliers_boxplot.png', dpi=300, bbox_inches='tight')
        plt.show()
        print("Boxplots saved as 'outliers_boxplot.png'")
    
    
    def analyze_price_types(self):
        """Phân tích các loại giá trong dữ liệu"""
        print("\n=== PRICE TYPE ANALYSIS ===")
        
        if 'price' not in self.df_cleaned.columns:
            print("No price column found")
            return
        
        price_types = {
            'total_billion': 0,     
            'total_million': 0,     
            'per_m2_billion': 0,    
            'per_m2_million': 0,    
            'unknown': 0            
        }
        
        for price in self.df_cleaned['price'].dropna():
            price_str = str(price).lower()
            
            if '/m2' in price_str or '/m²' in price_str or '/m' in price_str:
                if 'tỷ' in price_str or 'ty' in price_str:
                    price_types['per_m2_billion'] += 1
                elif 'triệu' in price_str or 'trieu' in price_str:
                    price_types['per_m2_million'] += 1
                else:
                    price_types['per_m2_million'] += 1  
            else:
                if 'tỷ' in price_str or 'ty' in price_str:
                    price_types['total_billion'] += 1
                elif 'triệu' in price_str or 'trieu' in price_str:
                    price_types['total_million'] += 1
                else:
                    price_types['unknown'] += 1
        
        print("Price type distribution:")
        for price_type, count in price_types.items():
            percentage = (count / len(self.df_cleaned)) * 100
            print(f"  {price_type}: {count} ({percentage:.1f}%)")
        
        return price_types

    def save_cleaned_data(self, output_file='data_cleaned.csv'):
        if self.df_cleaned is not None:
            self.df_cleaned.to_csv(output_file, index=False, encoding='utf-8-sig')
            print(f"Cleaned data saved to '{output_file}'")
        else:
            print("No cleaned data to save")
    
    def run_full_cleaning(self, outlier_method='cap'):
        print("STARTING DATA CLEANING PROCESS")
        
        if not self.load_data():
            return
        
        self.analyze_missing_values()
        self.handle_missing_values()
        self.extract_numeric_values()
        self.analyze_price_types()
        self.handle_outliers(method=outlier_method)
        self.create_boxplots()
        self.save_cleaned_data()
        
        print("DATA CLEANING COMPLETED!")

def main():
    cleaner = DataCleaner()
    cleaner.run_full_cleaning(outlier_method='cap')

if __name__ == "__main__":
    main()