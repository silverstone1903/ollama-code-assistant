"""
Test Scenarios for Ollama Code Assist MCP Server
=================================================

Bu dosya MCP server'ın tüm araçlarını test etmek için örnek kodlar içerir.
Her bölümü kopyalayıp MCP tool'larına gönderebilirsiniz.
"""

# =============================================================================
# 🧪 TEST 1: explain_code - Kod Açıklama
# =============================================================================
# Bu kodu MCP'ye gönderip açıklamasını isteyin

def binary_search(arr, target):
    left, right = 0, len(arr) - 1
    while left <= right:
        mid = (left + right) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1


# =============================================================================
# 🧪 TEST 2: complete_code - Kod Tamamlama
# =============================================================================
# |CURSOR| işareti olan yere tamamlama yapılacak

class DataProcessor:
    def __init__(self, data):
        self.data = data
    
    def filter_by_condition(self, condition):
        |CURSOR|


# =============================================================================
# 🧪 TEST 3: debug_code - Hata Ayıklama
# =============================================================================
# Bu kodda kasıtlı hatalar var, MCP'nin bulmasını isteyin

def calculate_average(numbers):
    total = 0
    for i in range(len(numbers) + 1):  # Bug: off-by-one error
        total += numbers[i]
    return total / len(numbers)  # Bug: ZeroDivisionError if empty

def find_max(lst):
    max_val = 0  # Bug: fails for negative numbers
    for item in lst:
        if item > max_val:
            max_val = item
    return max_val


# =============================================================================
# 🧪 TEST 4: refactor_code - Kod İyileştirme
# =============================================================================
# Bu kötü yazılmış kodu refactor etmesini isteyin

def process_data(d):
    r = []
    for i in range(len(d)):
        x = d[i]
        if x > 0:
            if x % 2 == 0:
                r.append(x * 2)
            else:
                r.append(x * 3)
        else:
            r.append(0)
    return r


# =============================================================================
# 🧪 TEST 5: document_code - Dokümantasyon
# =============================================================================
# Bu fonksiyona Google style docstring eklemesini isteyin

def merge_sorted_arrays(arr1, arr2):
    result = []
    i = j = 0
    
    while i < len(arr1) and j < len(arr2):
        if arr1[i] <= arr2[j]:
            result.append(arr1[i])
            i += 1
        else:
            result.append(arr2[j])
            j += 1
    
    result.extend(arr1[i:])
    result.extend(arr2[j:])
    return result


# =============================================================================
# 🧪 TEST 6: generate_tests - Test Üretme
# =============================================================================
# Bu sınıf için pytest testleri üretmesini isteyin

class Calculator:
    def add(self, a, b):
        return a + b
    
    def subtract(self, a, b):
        return a - b
    
    def multiply(self, a, b):
        return a * b
    
    def divide(self, a, b):
        if b == 0:
            raise ValueError("Cannot divide by zero")
        return a / b
    
    def power(self, base, exp):
        return base ** exp


# =============================================================================
# 🧪 TEST 7: review_code - Kod İnceleme
# =============================================================================
# Bu kodu güvenlik ve performans açısından incelemesini isteyin

import subprocess
import pickle

def execute_command(user_input):
    # Kullanıcı girdisini doğrudan çalıştır
    result = subprocess.run(user_input, shell=True, capture_output=True)
    return result.stdout.decode()

def load_user_data(file_path):
    with open(file_path, 'rb') as f:
        return pickle.load(f)  # Güvenlik riski

def search_in_list(items, query):
    results = []
    for item in items:
        if query in item:  # O(n*m) karmaşıklık
            results.append(item)
    return results


# =============================================================================
# 🧪 TEST 8: convert_to_python - Dil Dönüştürme
# =============================================================================
# Bu JavaScript kodunu Python'a çevirmesini isteyin

"""
// JavaScript kodu - bunu source_language: "javascript" ile gönderin

class EventEmitter {
    constructor() {
        this.events = {};
    }
    
    on(event, callback) {
        if (!this.events[event]) {
            this.events[event] = [];
        }
        this.events[event].push(callback);
    }
    
    emit(event, ...args) {
        if (this.events[event]) {
            this.events[event].forEach(cb => cb(...args));
        }
    }
    
    off(event, callback) {
        if (this.events[event]) {
            this.events[event] = this.events[event].filter(cb => cb !== callback);
        }
    }
}
"""
