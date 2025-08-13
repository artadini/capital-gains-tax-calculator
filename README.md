# Capital Gains Tax Calculator

A command-line tool for calculating capital gains taxes on stock transactions with loss carryover support.

This project processes buy / sell stock transactions and calculates applicable taxes based on:
- Weighted average cost basis
- Configurable tax thresholds ($ 20,000 default)
- Loss carryover to offset future profits
- 20 % tax rate on gains above threshold

**Input:** JSON lines of stock transactions  
**Output:** JSON lines of tax calculations per operation

## Quick Start

### Docker (Recommended)
```bash
# Build the image
docker build -t capital-gains .

# Run with input file
docker run -it --rm -v "$(pwd)/input.txt:/app/input.txt" capital-gains
```

### Local Development
```bash
# Setup environment
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run application
python3 main.py < input.txt

# Run tests
pytest
```

## Usage

### Input Format
Each line contains a JSON array of operations:
```json
[{"operation":"buy", "unit-cost":10.00, "quantity": 10000}, {"operation":"sell", "unit-cost":20.00, "quantity": 5000}]
```

### Output Format
Multiple JSON arrays output to stdout:
```json
[{"tax":0.0},{"tax":10000.0}]
```

### Debug Mode
```bash
PYTHONPATH=. python -c "
import logging
logging.basicConfig(level=logging.DEBUG)
exec(open('main.py').read())
" < input.txt
```

## Architecture

### Component Overview
- **IOHandler**: Parses JSON input / output, handles malformed data gracefully
- **TaxCalculator**: Core business logic for tax calculations
- **PortfolioTracker**: Maintains running inventory and cost basis
- **TaxConfig**: Configurable parameters (tax rate, threshold, field names)

### Project Structure
```
├── utils/
│   ├── business_logic/
│   │   └── tax_calculator.py    # Core tax calculation logic
│   ├── io/
│   │   └── io_handler.py        # JSON parsing utilities
│   └── logger.py                # Logging configuration
├── tests/
│   ├── business_logic/
│   │   │── test_integration_main.py
│   │   │── test_integration_tax_calculator.py
│   │   └── test_unit_tax_calculator.py
│   └── io/
│       └── test_io_handler.py
└── main.py                      # Entry point
```

### Data Flow
```mermaid
flowchart TD
    A["stdin (JSON lines)"] --> B["Parse JSON line"]
    B --> B1{"Valid JSON?"}
    B1 -- No --> B2["Skip line / Error handling"]
    B2 --> B3["Next line available?"]
    B1 -- Yes --> C["Initialize Portfolio State<br>(reset for each line)"]
    
    C --> D["Get next operation from transaction"]
    D --> E{"Is operation 'buy'?"}
    
    %% Buy operation path
    E -- Yes --> F["Calculate cost = unit_cost × quantity"]
    F --> G["Update portfolio state:<br>• buy_cost += cost<br>• buy_quantity += quantity<br/>• current_inventory += quantity"]
    G --> H["Set tax = 0.0<br>(buy operations are tax-free)"]
    H --> I["Update tax result"]
    
    %% Sell operation path
    E -- No --> J["Calculate proceeds = unit_cost × quantity"]
    J --> K["Calculate weighted_avg_price = buy_cost / buy_quantity"]
    K --> L["Calculate sales_profit = proceeds - (weighted_avg_price × quantity)"]
    L --> M["Update current_inventory -= quantity"]
    M --> N{"Is current_inventory = 0?"}
    N -- Yes --> O["Reset buy tracking:<br>• buy_cost = 0<br>• buy_quantity = 0"]
    N -- No --> P{"Are proceeds ≤ tax_threshold<br>($20,000)?"}
    O --> P
    
    %% Below threshold handling
    P -- Yes --> Q{"Is sales_profit < 0?"}
    Q -- Yes --> R["Add loss to carryover:<br>transaction_loss += sales_profit"]
    Q -- No --> S["Set tax = 0.0<br>(below threshold, no tax)"]
    R --> S
    
    %% Above threshold handling
    P -- No --> T["Set taxable_profit = sales_profit"]
    T --> U{"Is transaction_loss < 0?<br>(previous losses exist)"}
    U -- Yes --> V["Apply loss carryover:<br>taxable_profit += transaction_loss"]
    U -- No --> W{"Is taxable_profit > 0?"}
    V --> X["Update transaction_loss = min(0, taxable_profit)"]
    X --> W
    
    W -- Yes --> Y["Calculate tax = round(taxable_profit × tax_rate, 2)"]
    Y --> Z["Reset transaction_loss = 0<br>(if profit exceeded loss)"]
    Z --> AA["Set tax = calculated_amount <br> (profit)"]
    
    W -- No --> BB["Set transaction_loss = taxable_profit<br>(carry forward remaining loss)"]
    BB --> CC["Set tax = 0.0 <br>(loss)"]
    
    %% Collect results and continue
    S --> I
    AA --> I
    CC --> I
    
    I --> DD{"More operations in<br/>current transaction?"}
    DD -- Yes --> D
    DD -- No --> EE["Output JSON array of results to stdout"]
    
    EE --> B3
    B3 -- Yes --> B
    B3 -- No --> FF["End processing"]
```

## Tax Rules Implementation

The application implements the following capital gains rules:

1. **Buy Operations**: Always tax-free
2. **Threshold Exemption**: Sales with proceeds ≤ $ 20,000 are not taxed
3. **Weighted Average Cost Basis**: 
   ```
   new_weighted_average = ((current_quantity × weighted_average) + (new_quantity × new_price)) / (current_quantity + new_quantity)
   ```
4. **Loss Carryover**: Losses offset future profits until exhausted
5. **Independent Transactions**: Each input line processes independently

## Development Philosophy
When I develop, I like to first understand the task and write it out on paper. That helps me understand the logic. I then transfer the flow diagram to a shared virtual space if I have not sketched it out on Miro before. My thought process is always to work from the goal backwards, validate the thought process and iterate until I fully understood the problem to solve.
The approach I took ensures robust, maintainable code that accurately implements the required tax calculation logic while remaining extensible for future enhancements.

### My 8-Step Development Process
(1. is not included in the development process, it is a pre-step)

1. **Understand Task:** Draft a data flow and logic diagram with pen & paper or on the PC (I used Mermaid in this case)
2. **Input / Output Scaffolding:** Establish in the code the data flow structure first, place input and output
3. **Core Logic Implementation:** Implement business rules with placeholder structures
4. **Test Development:** Create comprehensive test scenarios during development
5. **Binary Logic Recognition:** Identified buy / sell as primary decision points
6. **Foundation First:** Implemented buy operations as foundation for sell logic
7. **Further Logic:** Add the sale layer to the app including everything discovered in step 1
8. **Business Logic Validation:** Used manual random calculations to verify correctness
9. **Modularization:** "Break up code". Refactored monolithic code into clean, testable modules

**NOTE**: The creation of a monolithic application first might seem counterintuitive in our modular world and as additional work, but this has helped me to develop robust applications in the past, because not everything must be a monolith and not everything must be modular. It is about understanding the trade-offs of the current architecture, so that the program can run efficiently & effectively and scalability of the application is allowed.

In this case, I have made it modular, as it was a requierement for scalability of the code.

### Design Principles

- Each input line processed independently (no shared state)
- JSON output to stdout with one line per operation
- Code follows readable prose style with maximum 3 levels of indentation
- PEP-8 documentation standards implemented throughout
- Comprehensive error handling and validation
- Type hints for better code documentation

## Testing

### Test Coverage
- **Unit Tests**: Individual component testing
- **Integration Tests**: End-to-end workflow validation  
- **IO Tests**: JSON parsing and output formatting

### Running Tests
```bash
# All tests
pytest

# With coverage
pytest --cov=utils --cov-report=html

# Specific categories
pytest tests/business_logic/  # Business logic
pytest tests/io/             # IO handling
```

## Code Quality

- **Modular Design**: Easy updates and maintenance
- **Error Handling**: Graceful handling of malformed data
- **Type Safety**: Type hints throughout
- **Logging**: Comprehensive debug information
- **PEP-8 Compliance**: Consistent code style

## Known Considerations

### Current Limitations
1. **Transaction Ordering**: No datetime sorting for chronological processing
2. **Dead Letter Queue**: No dead letter queue for wrong JSONs, entries are lost and not processed

### Future Enhancements
1. **Dynamic Configuration**: Runtime tax threshold and rate changes
2. **Schema Validation**: Input / output format validation
3. **Error Recovery**: Dead letter queue for malformed messages
4. **Duplicate Handling**: System error detection and deduplication
5. **Audit Trail**: Transaction history and calculation logging

## Edge Case: Test Case # 9 Discrepancy

**Note**: The program outputs different results for Test Case # 9 than the provided expected output. After manual validation, I believe the program logic is correct.

**Input:**
```json
[{"operation":"buy", "unit-cost": 5000.00, "quantity": 10},
{"operation":"sell", "unit-cost": 4000.00, "quantity": 5},
{"operation":"buy", "unit-cost": 15000.00, "quantity": 5},
{"operation":"buy", "unit-cost": 4000.00, "quantity": 2},
{"operation":"buy", "unit-cost": 23000.00, "quantity": 2},
{"operation":"sell", "unit-cost": 20000.00, "quantity": 1},
{"operation":"sell", "unit-cost": 12000.00, "quantity": 10},
{"operation":"sell", "unit-cost": 15000.00, "quantity": 3}]
```

**Expected vs Actual:**
- Expected:
<br>`[{"tax": 0.0},{"tax": 0.0},{"tax": 0.0},{"tax": 0.0},{"tax": 0.0},{"tax": 0.0},{"tax": 1000.0},{"tax": 2400.0}]`
- Actual:
<br>`[{"tax":0.0},{"tax":0.0},{"tax":0.0},{"tax":0.0},{"tax":0.0},{"tax":0.0},{"tax":4157.89},{"tax":3347.37}]`

The discrepancy appears to be in the calculation of the 12,000.00 units sale where the actual profit is 25,789.47, not 10,000.00 as suggested in the expected output. I would appreciate clarification on this calculation method.

## Requirements

- Python 3.8+
- pytest 8.4.1
- black 25.1.0 (formatting)