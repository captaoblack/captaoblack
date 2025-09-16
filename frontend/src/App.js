import React, { useState, useEffect, useMemo } from 'react';
import './App.css';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { Line } from 'react-chartjs-2';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

function App() {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({
    data_compra: '',
    valor_usd: '',
    quantidade_satoshi: ''
  });
  const [bitcoinPrice, setBitcoinPrice] = useState(null);
  const [calculatingSatoshi, setCalculatingSatoshi] = useState(false);

  const backendUrl = process.env.REACT_APP_BACKEND_URL;

  // Fetch dashboard data
  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      const response = await fetch(`${backendUrl}/api/dashboard-data`);
      const data = await response.json();
      setDashboardData(data);
      setBitcoinPrice(data.bitcoin_price);
    } catch (error) {
      console.error('Erro ao buscar dados:', error);
    } finally {
      setLoading(false);
    }
  };

  // Fetch Bitcoin price for form calculations
  const fetchBitcoinPrice = async () => {
    try {
      const response = await fetch(`${backendUrl}/api/bitcoin-price`);
      const data = await response.json();
      setBitcoinPrice(data.price_usd);
    } catch (error) {
      console.error('Erro ao buscar preço do Bitcoin:', error);
    }
  };

  // Calculate satoshi amount based on USD value
  const calculateSatoshi = async (valorUsd) => {
    if (!valorUsd || valorUsd <= 0) {
      setFormData(prev => ({ ...prev, quantidade_satoshi: '' }));
      return;
    }

    setCalculatingSatoshi(true);
    try {
      // Use current Bitcoin price or fetch if not available
      let currentPrice = bitcoinPrice;
      if (!currentPrice) {
        const response = await fetch(`${backendUrl}/api/bitcoin-price`);
        const data = await response.json();
        currentPrice = data.price_usd;
        setBitcoinPrice(currentPrice);
      }

      // Calculate satoshi: (USD / BTC_price) * 100,000,000
      const btcAmount = parseFloat(valorUsd) / currentPrice;
      const satoshiAmount = Math.round(btcAmount * 100000000);
      
      setFormData(prev => ({ 
        ...prev, 
        quantidade_satoshi: satoshiAmount.toString() 
      }));
    } catch (error) {
      console.error('Erro ao calcular satoshi:', error);
    } finally {
      setCalculatingSatoshi(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  // Handle form submission
  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const response = await fetch(`${backendUrl}/api/purchases`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ...formData,
          valor_usd: parseFloat(formData.valor_usd),
          quantidade_satoshi: parseInt(formData.quantidade_satoshi)
        }),
      });

      if (response.ok) {
        setFormData({ data_compra: '', valor_usd: '', quantidade_satoshi: '' });
        setShowForm(false);
        fetchDashboardData(); // Refresh data
      }
    } catch (error) {
      console.error('Erro ao criar compra:', error);
    }
  };

  // Handle USD value change and auto-calculate satoshi
  const handleUsdChange = (e) => {
    const value = e.target.value;
    setFormData(prev => ({ ...prev, valor_usd: value }));
    
    // Debounce the calculation
    const timeoutId = setTimeout(() => {
      calculateSatoshi(value);
    }, 500);

    return () => clearTimeout(timeoutId);
  };

  // Delete purchase
  const deletePurchase = async (purchaseId) => {
    try {
      const response = await fetch(`${backendUrl}/api/purchases/${purchaseId}`, {
        method: 'DELETE'
      });

      if (response.ok) {
        fetchDashboardData(); // Refresh data
      }
    } catch (error) {
      console.error('Erro ao deletar compra:', error);
    }
  };

  // Format currency
  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'USD'
    }).format(value);
  };

  // Format number
  const formatNumber = (value) => {
    return new Intl.NumberFormat('pt-BR').format(value);
  };

  // Format date
  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('pt-BR');
  };

  // Generate chart data
  const chartData = useMemo(() => {
    if (!dashboardData || !dashboardData.purchases.length) {
      return null;
    }

    // Sort purchases by date
    const sortedPurchases = [...dashboardData.purchases].sort((a, b) => 
      new Date(a.data_compra) - new Date(b.data_compra)
    );

    const labels = [];
    const investedData = [];
    const currentValueData = [];
    
    let cumulativeInvested = 0;
    let cumulativeSatoshi = 0;

    sortedPurchases.forEach((purchase) => {
      cumulativeInvested += purchase.valor_usd;
      cumulativeSatoshi += purchase.quantidade_satoshi;
      
      const currentValue = (cumulativeSatoshi / 100000000) * dashboardData.bitcoin_price;
      
      labels.push(formatDate(purchase.data_compra));
      investedData.push(cumulativeInvested);
      currentValueData.push(currentValue);
    });

    return {
      labels,
      datasets: [
        {
          label: 'Valor Investido',
          data: investedData,
          borderColor: 'rgb(59, 130, 246)',
          backgroundColor: 'rgba(59, 130, 246, 0.1)',
          tension: 0.4,
        },
        {
          label: 'Valor Atual',
          data: currentValueData,
          borderColor: 'rgb(249, 115, 22)',
          backgroundColor: 'rgba(249, 115, 22, 0.1)',
          tension: 0.4,
        },
      ],
    };
  }, [dashboardData]);

  const chartOptions = {
    responsive: true,
    plugins: {
      legend: {
        position: 'top',
      },
      title: {
        display: true,
        text: 'Evolução do Investimento em Bitcoin',
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        ticks: {
          callback: function(value) {
            return new Intl.NumberFormat('pt-BR', {
              style: 'currency',
              currency: 'USD'
            }).format(value);
          }
        }
      }
    },
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-orange-500"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 bg-orange-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">₿</span>
              </div>
              <h1 className="text-2xl font-bold text-gray-900">Bitcoin Dashboard</h1>
            </div>
            <button
              onClick={() => setShowForm(!showForm)}
              className="bg-orange-500 hover:bg-orange-600 text-white px-4 py-2 rounded-lg font-medium transition-colors"
            >
              {showForm ? 'Cancelar' : 'Nova Compra'}
            </button>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Chart Section */}
        {chartData && (
          <div className="bg-white rounded-xl shadow-sm p-6 border mb-8">
            <Line data={chartData} options={chartOptions} />
          </div>
        )}

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <div className="bg-white rounded-xl shadow-sm p-6 border">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Preço Atual</p>
                <p className="text-2xl font-bold text-gray-900">
                  {dashboardData ? formatCurrency(dashboardData.bitcoin_price) : '-'}
                </p>
              </div>
              <div className="w-12 h-12 bg-orange-100 rounded-lg flex items-center justify-center">
                <span className="text-orange-600 font-bold">₿</span>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-xl shadow-sm p-6 border">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Total Investido</p>
                <p className="text-2xl font-bold text-gray-900">
                  {dashboardData ? formatCurrency(dashboardData.total_invested_usd) : '-'}
                </p>
              </div>
              <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
                <span className="text-blue-600 font-bold">$</span>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-xl shadow-sm p-6 border">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Valor Atual</p>
                <p className="text-2xl font-bold text-gray-900">
                  {dashboardData ? formatCurrency(dashboardData.current_value_usd) : '-'}
                </p>
              </div>
              <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
                <span className="text-green-600 font-bold">📈</span>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-xl shadow-sm p-6 border">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Lucro/Prejuízo</p>
                <p className={`text-2xl font-bold ${dashboardData && dashboardData.profit_loss_usd >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                  {dashboardData ? formatCurrency(dashboardData.profit_loss_usd) : '-'}
                </p>
                <p className={`text-sm font-medium ${dashboardData && dashboardData.profit_loss_percentage >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                  {dashboardData ? `${dashboardData.profit_loss_percentage.toFixed(2)}%` : '-'}
                </p>
              </div>
              <div className={`w-12 h-12 rounded-lg flex items-center justify-center ${dashboardData && dashboardData.profit_loss_usd >= 0 ? 'bg-green-100' : 'bg-red-100'}`}>
                <span className={dashboardData && dashboardData.profit_loss_usd >= 0 ? 'text-green-600' : 'text-red-600'}>
                  {dashboardData && dashboardData.profit_loss_usd >= 0 ? '📈' : '📉'}
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Form */}
        {showForm && (
          <div className="bg-white rounded-xl shadow-sm p-6 border mb-8">
            <h2 className="text-xl font-bold text-gray-900 mb-6">Nova Compra de Bitcoin</h2>
            <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Data da Compra
                </label>
                <input
                  type="date"
                  value={formData.data_compra}
                  onChange={(e) => setFormData({...formData, data_compra: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-orange-500 focus:border-transparent"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Valor em USD
                </label>
                <input
                  type="number"
                  step="0.01"
                  value={formData.valor_usd}
                  onChange={handleUsdChange}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-orange-500 focus:border-transparent"
                  placeholder="0.00"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Quantidade em Satoshi
                  {calculatingSatoshi && (
                    <span className="text-orange-500 text-xs ml-2">Calculando...</span>
                  )}
                </label>
                <input
                  type="number"
                  value={formData.quantidade_satoshi}
                  readOnly
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg bg-gray-50 text-gray-600 cursor-not-allowed"
                  placeholder="Calculado automaticamente"
                />
                <p className="text-xs text-gray-500 mt-1">
                  Calculado automaticamente baseado no valor USD e preço atual do Bitcoin
                </p>
              </div>
              <div className="md:col-span-3">
                <button
                  type="submit"
                  className="bg-orange-500 hover:bg-orange-600 text-white px-6 py-2 rounded-lg font-medium transition-colors"
                >
                  Adicionar Compra
                </button>
              </div>
            </form>
          </div>
        )}

        {/* Purchases List */}
        <div className="bg-white rounded-xl shadow-sm border">
          <div className="p-6 border-b">
            <h2 className="text-xl font-bold text-gray-900">Histórico de Compras</h2>
          </div>
          <div className="overflow-x-auto">
            {dashboardData && dashboardData.purchases.length > 0 ? (
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Data da Compra
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Valor USD
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Quantidade (Satoshi)
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Valor Atual
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Ações
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {dashboardData.purchases.map((purchase, index) => {
                    const currentValue = (purchase.quantidade_satoshi / 100000000) * dashboardData.bitcoin_price;
                    const profitLoss = currentValue - purchase.valor_usd;
                    
                    return (
                      <tr key={purchase.id || index} className="hover:bg-gray-50">
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                          {formatDate(purchase.data_compra)}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                          {formatCurrency(purchase.valor_usd)}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                          {formatNumber(purchase.quantidade_satoshi)}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm">
                          <div>
                            <div className="text-gray-900">{formatCurrency(currentValue)}</div>
                            <div className={`text-xs ${profitLoss >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                              {profitLoss >= 0 ? '+' : ''}{formatCurrency(profitLoss)}
                            </div>
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          <button
                            onClick={() => deletePurchase(purchase.id)}
                            className="text-red-600 hover:text-red-900 font-medium"
                          >
                            Excluir
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            ) : (
              <div className="px-6 py-12 text-center">
                <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
                  <span className="text-gray-400 text-xl">₿</span>
                </div>
                <h3 className="text-lg font-medium text-gray-900 mb-2">Nenhuma compra encontrada</h3>
                <p className="text-gray-500">Adicione sua primeira compra de Bitcoin para começar a acompanhar seu investimento.</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;