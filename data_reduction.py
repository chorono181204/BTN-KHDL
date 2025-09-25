#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import seaborn as sns

class DataReducer:
    def __init__(self, csv_file='data_standardized.csv'):
        self.csv_file = csv_file
        self.df = None
        self.numeric_data = None
        self.pca = None
        self.explained_variance_ratio = None
        
    def load_data(self):
        try:
            self.df = pd.read_csv(self.csv_file, encoding='utf-8-sig')
            print(f"Loaded {len(self.df)} records from {self.csv_file}")
            return True
        except Exception as e:
            print(f"Error loading data: {e}")
            return False
    
    def prepare_numeric_data(self):
        numeric_columns = ['area_numeric', 'price_per_m2', 'bedrooms_numeric', 'bathrooms_numeric']
        available_columns = [col for col in numeric_columns if col in self.df.columns]
        
        if not available_columns:
            print("No numeric columns found")
            return False
            
        self.numeric_data = self.df[available_columns].dropna()
        self.numeric_columns = available_columns
        
        print(f"Prepared {len(self.numeric_data)} records with {len(available_columns)} numeric columns")
        print(f"Columns: {available_columns}")
        return True
    
    def standardize_data(self):
        scaler = StandardScaler()
        self.data_scaled = scaler.fit_transform(self.numeric_data)
        print("Data standardized for PCA")
        return self.data_scaled
    
    def perform_pca(self, n_components=None):
        if not hasattr(self, 'data_scaled'):
            print("Data not standardized yet")
            return None
            
        if n_components is None:
            n_components = min(len(self.numeric_columns), len(self.data_scaled))
            
        self.pca = PCA(n_components=n_components)
        self.pca_result = self.pca.fit_transform(self.data_scaled)
        self.explained_variance_ratio = self.pca.explained_variance_ratio_
        
        print(f"\n=== PCA ANALYSIS ===")
        print(f"Original dimensions: {self.data_scaled.shape[1]}")
        print(f"Reduced dimensions: {self.pca_result.shape[1]}")
        
        cumulative_variance = np.cumsum(self.explained_variance_ratio)
        
        for i, (var_ratio, cum_var) in enumerate(zip(self.explained_variance_ratio, cumulative_variance)):
            print(f"PC{i+1}: {var_ratio:.4f} ({var_ratio*100:.2f}%) - Cumulative: {cum_var:.4f} ({cum_var*100:.2f}%)")
        
        return self.pca_result
    
    def find_optimal_components(self, variance_threshold=0.95):
        if not hasattr(self, 'explained_variance_ratio'):
            print("PCA not performed yet")
            return None
            
        cumulative_variance = np.cumsum(self.explained_variance_ratio)
        optimal_components = np.argmax(cumulative_variance >= variance_threshold) + 1
        
        print(f"\n=== OPTIMAL COMPONENTS ANALYSIS ===")
        print(f"To retain {variance_threshold*100}% variance: {optimal_components} components needed")
        print(f"Variance retained: {cumulative_variance[optimal_components-1]:.4f} ({cumulative_variance[optimal_components-1]*100:.2f}%)")
        
        return optimal_components
    
    def create_pca_dataframe(self, n_components=None):
        if not hasattr(self, 'pca_result'):
            print("PCA not performed yet")
            return None
            
        if n_components is None:
            n_components = self.pca_result.shape[1]
            
        pc_columns = [f'PC{i+1}' for i in range(n_components)]
        pca_df = pd.DataFrame(self.pca_result[:, :n_components], columns=pc_columns)
        
        print(f"\n=== PCA DATAFRAME CREATED ===")
        print(f"Shape: {pca_df.shape}")
        print(f"Columns: {pc_columns}")
        
        return pca_df
    
    def plot_variance_explained(self):
        if not hasattr(self, 'explained_variance_ratio'):
            print("PCA not performed yet")
            return
            
        plt.figure(figsize=(12, 5))
        
        plt.subplot(1, 2, 1)
        plt.bar(range(1, len(self.explained_variance_ratio) + 1), self.explained_variance_ratio)
        plt.xlabel('Principal Component')
        plt.ylabel('Explained Variance Ratio')
        plt.title('Explained Variance by Component')
        plt.grid(True, alpha=0.3)
        
        plt.subplot(1, 2, 2)
        cumulative_variance = np.cumsum(self.explained_variance_ratio)
        plt.plot(range(1, len(cumulative_variance) + 1), cumulative_variance, 'bo-')
        plt.axhline(y=0.95, color='r', linestyle='--', label='95% threshold')
        plt.xlabel('Number of Components')
        plt.ylabel('Cumulative Explained Variance')
        plt.title('Cumulative Explained Variance')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('pca_variance_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
        print("Variance analysis plot saved as 'pca_variance_analysis.png'")
    
    def plot_pca_2d(self, n_components=2):
        if not hasattr(self, 'pca_result'):
            print("PCA not performed yet")
            return
            
        if n_components < 2:
            print("Need at least 2 components for 2D plot")
            return
            
        plt.figure(figsize=(10, 8))
        plt.scatter(self.pca_result[:, 0], self.pca_result[:, 1], alpha=0.6)
        plt.xlabel(f'PC1 ({self.explained_variance_ratio[0]:.2%} variance)')
        plt.ylabel(f'PC2 ({self.explained_variance_ratio[1]:.2%} variance)')
        plt.title('PCA 2D Projection')
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('pca_2d_projection.png', dpi=300, bbox_inches='tight')
        plt.show()
        print("2D PCA projection saved as 'pca_2d_projection.png'")
    
    def analyze_component_loadings(self):
        if not hasattr(self, 'pca'):
            print("PCA not performed yet")
            return None
            
        loadings = self.pca.components_.T
        loadings_df = pd.DataFrame(loadings, 
                                 columns=[f'PC{i+1}' for i in range(loadings.shape[1])],
                                 index=self.numeric_columns)
        
        print(f"\n=== COMPONENT LOADINGS ===")
        print(loadings_df.round(4))
        
        plt.figure(figsize=(10, 6))
        sns.heatmap(loadings_df, annot=True, cmap='RdBu_r', center=0, 
                   fmt='.3f', cbar_kws={'label': 'Loading'})
        plt.title('PCA Component Loadings')
        plt.tight_layout()
        plt.savefig('pca_loadings_heatmap.png', dpi=300, bbox_inches='tight')
        plt.show()
        print("Component loadings heatmap saved as 'pca_loadings_heatmap.png'")
        
        return loadings_df
    
    def save_reduced_data(self, n_components=None, output_file='data_reduced.csv'):
        if not hasattr(self, 'pca_result'):
            print("PCA not performed yet")
            return
            
        if n_components is None:
            n_components = self.pca_result.shape[1]
            
        pca_df = self.create_pca_dataframe(n_components)
        
        if pca_df is not None:
            combined_df = self.df.copy()
            for i, col in enumerate(pca_df.columns):
                combined_df[col] = pca_df[col]
            
            combined_df.to_csv(output_file, index=False, encoding='utf-8-sig')
            print(f"Reduced data saved to '{output_file}'")
            print(f"Original features: {len(self.numeric_columns)}")
            print(f"Reduced features: {n_components}")
            print(f"Compression ratio: {n_components/len(self.numeric_columns):.2%}")
    
    def run_full_reduction(self, variance_threshold=0.95):
        print("STARTING DATA DIMENSIONALITY REDUCTION")
        
        if not self.load_data():
            return
            
        if not self.prepare_numeric_data():
            return
            
        self.standardize_data()
        self.perform_pca()
        
        optimal_components = self.find_optimal_components(variance_threshold)
        
        self.plot_variance_explained()
        self.plot_pca_2d()
        self.analyze_component_loadings()
        
        self.save_reduced_data(optimal_components)
        
        print("DATA DIMENSIONALITY REDUCTION COMPLETED!")

def main():
    reducer = DataReducer()
    reducer.run_full_reduction(variance_threshold=0.95)

if __name__ == "__main__":
    main()

