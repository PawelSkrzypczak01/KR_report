import pandas as pd
import yfinance as yf

def get_current_price(ticker):
    """
    Gets the latest available closing price for a single ticker.
    """
    try:
        yfinance_ticker = ticker.replace('.PL', '') + '.WA'
        data = yf.download(yfinance_ticker, period="5d", auto_adjust=True, progress=False)
        if not data.empty:
            close_data = data['Close']
            value_array = close_data.values
            last_price = value_array.flatten()[-1]
            return float(last_price)
    except Exception as e:
        print(f"Could not get price for {ticker}: {e}")
    return None

def analyze_portfolio_with_returns(open_path, closed_path):
    """
    Calculates current portfolio state, cost basis, and returns.
    """
    try:
        df_open = pd.read_excel(open_path)
        df_closed = pd.read_excel(closed_path)

        required_cols = ['Symbol', 'Volume', 'Open price']
        if not all(col in df_open.columns for col in required_cols) or not all(col in df_closed.columns for col in ['Symbol', 'Volume']):
            print(f"Error: 'Otwarte.xlsx' must have {required_cols}. 'Zamkniete.xlsx' must have ['Symbol', 'Volume'].")
            return

        # 1. Calculate VWAP from all open positions (purchases)
        df_open['Purchase Value'] = df_open['Volume'] * df_open['Open price']
        purchase_summary = df_open.groupby('Symbol').agg(
            Total_Purchase_Volume=('Volume', 'sum'),
            Total_Purchase_Value=('Purchase Value', 'sum')
        ).reset_index()
        purchase_summary['VWAP'] = purchase_summary['Total_Purchase_Value'] / purchase_summary['Total_Purchase_Volume']

        # 2. Calculate net holdings
        open_volume = df_open.groupby('Symbol')['Volume'].sum()
        closed_volume = df_closed.groupby('Symbol')['Volume'].sum()
        net_holdings = open_volume.subtract(closed_volume, fill_value=0).reset_index()
        net_holdings.columns = ['Symbol', 'Net Shares']

        # 3. Filter for currently held assets and merge with VWAP data
        current_portfolio = net_holdings[net_holdings['Net Shares'] > 0].copy()
        current_portfolio = pd.merge(current_portfolio, purchase_summary[['Symbol', 'VWAP']], on='Symbol', how='left')

        if current_portfolio.empty:
            print("No current holdings found.")
            return

        # 4. Get current prices and calculate returns
        print("Fetching current market prices...")
        current_portfolio['Current Price'] = current_portfolio['Symbol'].apply(get_current_price)
        current_portfolio.dropna(subset=['Current Price'], inplace=True)
        
        current_portfolio['Cost Basis'] = current_portfolio['Net Shares'] * current_portfolio['VWAP']
        current_portfolio['Market Value'] = current_portfolio['Net Shares'] * current_portfolio['Current Price']
        current_portfolio['Return (PLN)'] = current_portfolio['Market Value'] - current_portfolio['Cost Basis']
        current_portfolio['Return (%)'] = (current_portfolio['Return (PLN)'] / current_portfolio['Cost Basis']).fillna(0)

        # 5. Display results for each position
        print("\\n--- Portfolio Holdings & Returns ---")
        # Format for better readability
        current_portfolio['VWAP'] = current_portfolio['VWAP'].map('{:,.2f}'.format)
        current_portfolio['Current Price'] = current_portfolio['Current Price'].map('{:,.2f}'.format)
        current_portfolio['Cost Basis'] = current_portfolio['Cost Basis'].map('{:,.2f}'.format)
        current_portfolio['Market Value'] = current_portfolio['Market Value'].map('{:,.2f}'.format)
        current_portfolio['Return (PLN)'] = current_portfolio['Return (PLN)'].map('{:,.2f}'.format)
        current_portfolio['Return (%)'] = current_portfolio['Return (%)'].map('{:.2%}'.format)
        
        print(current_portfolio[['Symbol', 'Net Shares', 'VWAP', 'Current Price', 'Cost Basis', 'Market Value', 'Return (PLN)', 'Return (%)']].to_string(index=False))

        # 6. Calculate and display total portfolio summary
        total_cost_basis = pd.to_numeric(current_portfolio['Cost Basis'].str.replace(',', '')).sum()
        total_market_value = pd.to_numeric(current_portfolio['Market Value'].str.replace(',', '')).sum()
        total_return_pln = total_market_value - total_cost_basis
        total_return_percent = (total_return_pln / total_cost_basis) if total_cost_basis != 0 else 0

        print("\\n--- Total Portfolio Summary ---")
        print(f"Total Cost Basis:     {total_cost_basis:,.2f} PLN")
        print(f"Total Market Value:   {total_market_value:,.2f} PLN")
        print(f"Total Return:         {total_return_pln:,.2f} PLN ({total_return_percent:.2%})")

    except FileNotFoundError as e:
        print(f"Error: File not found - {e.filename}")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    open_file = 'input/Otwarte.xlsx'
    closed_file = 'input/Zamkniete.xlsx'
    analyze_portfolio_with_returns(open_file, closed_file)
