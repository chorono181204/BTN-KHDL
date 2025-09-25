#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, MinMaxScaler
class DataStandardizer:
    def __init__(self, csv_file='data_cleaned.csv'):
        self.csv_file = csv_file
        self.df = None
        self.df_standardized = None
        self.scaler_zscore = StandardScaler()
        self.scaler_minmax = MinMaxScaler()
        
    def load_data(self):
        try:
            self.df = pd.read_csv(self.csv_file, encoding='utf-8-sig')
            print(f"Loaded {len(self.df)} records from {self.csv_file}")
            return True
        except Exception as e:
            print(f"Error loading data: {e}")
            return False
    
    def prepare_numeric_data(self):
        if self.df is None:
            print("No data loaded")
            return False
            
        self.df_standardized = self.df.copy()
        
        numeric_columns = ['area_numeric', 'price_per_m2', 'bedrooms_numeric', 'bathrooms_numeric']
        available_columns = [col for col in numeric_columns if col in self.df_standardized.columns]
        
        if not available_columns:
            print("No numeric columns found for standardization")
            return False
            
        self.numeric_data = self.df_standardized[available_columns].dropna()
        self.numeric_columns = available_columns
        
        print(f"Prepared {len(self.numeric_data)} records with {len(available_columns)} numeric columns")
        return True
    
    def z_score_normalization(self):
        if not hasattr(self, 'numeric_data'):
            print("No numeric data prepared")
            return None
            
        print("\n=== Z-SCORE NORMALIZATION ===")
        
        zscore_data = self.numeric_data.copy()
        
        for column in self.numeric_columns:
            if column in zscore_data.columns:
                mean_val = zscore_data[column].mean()
                std_val = zscore_data[column].std()
                
                zscore_data[f'{column}_zscore'] = (zscore_data[column] - mean_val) / std_val
                
                print(f"{column}: mean={mean_val:.2f}, std={std_val:.2f}")
        
        self.zscore_data = zscore_data
        print("Z-score normalization completed")
        return zscore_data
    
    def min_max_scaling(self):
        if not hasattr(self, 'numeric_data'):
            print("No numeric data prepared")
            return None
            
        print("\n=== MIN-MAX SCALING ===")
        
        minmax_data = self.numeric_data.copy()
        
        for column in self.numeric_columns:
            if column in minmax_data.columns:
                min_val = minmax_data[column].min()
                max_val = minmax_data[column].max()
                
                minmax_data[f'{column}_minmax'] = (minmax_data[column] - min_val) / (max_val - min_val)
                
                print(f"{column}: min={min_val:.2f}, max={max_val:.2f}")
        
        self.minmax_data = minmax_data
        print("Min-Max scaling completed")
        return minmax_data
    
    def sklearn_standardization(self):
        if not hasattr(self, 'numeric_data'):
            print("No numeric data prepared")
            return None
            
        print("\n=== SKLEARN STANDARDIZATION ===")
        
        sklearn_data = self.numeric_data.copy()
        
        zscore_scaled = self.scaler_zscore.fit_transform(sklearn_data[self.numeric_columns])
        minmax_scaled = self.scaler_minmax.fit_transform(sklearn_data[self.numeric_columns])
        
        for i, column in enumerate(self.numeric_columns):
            sklearn_data[f'{column}_sklearn_zscore'] = zscore_scaled[:, i]
            sklearn_data[f'{column}_sklearn_minmax'] = minmax_scaled[:, i]
        
        self.sklearn_data = sklearn_data
        print("Sklearn standardization completed")
        return sklearn_data
    
    def compare_methods(self):
        if not all(hasattr(self, attr) for attr in ['zscore_data', 'minmax_data', 'sklearn_data']):
            print("Not all standardization methods completed")
            return
            
        print("\n=== COMPARISON OF STANDARDIZATION METHODS ===")
        
        for column in self.numeric_columns:
            print(f"\n{column}:")
            print(f"  Original: mean={self.numeric_data[column].mean():.4f}, std={self.numeric_data[column].std():.4f}")
            print(f"  Z-score: mean={self.zscore_data[f'{column}_zscore'].mean():.4f}, std={self.zscore_data[f'{column}_zscore'].std():.4f}")
            print(f"  Min-Max: min={self.minmax_data[f'{column}_minmax'].min():.4f}, max={self.minmax_data[f'{column}_minmax'].max():.4f}")
            print(f"  Sklearn Z: mean={self.sklearn_data[f'{column}_sklearn_zscore'].mean():.4f}, std={self.sklearn_data[f'{column}_sklearn_zscore'].std():.4f}")
            print(f"  Sklearn MM: min={self.sklearn_data[f'{column}_sklearn_minmax'].min():.4f}, max={self.sklearn_data[f'{column}_sklearn_minmax'].max():.4f}")
    
    def save_standardized_data(self, output_file='data_standardized.csv'):
        if not hasattr(self, 'zscore_data') or not hasattr(self, 'minmax_data'):
            print("No standardized data to save")
            return
            
        combined_data = self.df_standardized.copy()
        
        for column in self.numeric_columns:
            if f'{column}_zscore' in self.zscore_data.columns:
                combined_data[f'{column}_zscore'] = self.zscore_data[f'{column}_zscore']
            if f'{column}_minmax' in self.minmax_data.columns:
                combined_data[f'{column}_minmax'] = self.minmax_data[f'{column}_minmax']
        
        combined_data.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"Standardized data saved to '{output_file}'")
    
    def run_full_standardization(self):
        print("STARTING DATA STANDARDIZATION PROCESS")
        
        if not self.load_data():
            return
            
        if not self.prepare_numeric_data():
            return
            
        self.z_score_normalization()
        self.min_max_scaling()
        self.sklearn_standardization()
        self.compare_methods()
        self.save_standardized_data()
        
        print("DATA STANDARDIZATION COMPLETED!")

def main():
    standardizer = DataStandardizer()
    standardizer.run_full_standardization()

if __name__ == "__main__":
    main()
