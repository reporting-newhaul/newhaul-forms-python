<?php

/**
 * Multi-Site Dashboard: Road Supervisors Scheduling Dashboard 
 * Updated to show roster vs MTData data matching from v_roster_kinesis_matches view
 * 
 * CHANGES (Nov 13, 2025):
 * - Added clickable breathalyzer circles with persistent popup tooltips
 * - Popup displays same information as hover tooltip
 * - Click away to dismiss popup
 * - Applied to desktop/mobile views and dynamically loaded data
 */

// Set timezone
date_default_timezone_set('Australia/Perth');

// Include database connection
require_once 'db_conn.php';

// Performance logging helper
function logPerformance($label, $start_time = null) {
    static $last_time = null;
    $current_time = microtime(true);
    
    if ($start_time !== null) {
        $elapsed = round(($current_time - $start_time) * 1000, 2);
        error_log("PERF: $label took {$elapsed}ms");
    } elseif ($last_time !== null) {
        $elapsed = round(($current_time - $last_time) * 1000, 2);
        error_log("PERF: $label (+{$elapsed}ms from last checkpoint)");
    } else {
        error_log("PERF: $label - Starting");
    }
    
    $last_time = $current_time;
    return $current_time;
}

$script_start = logPerformance("Script Start");

// Handle AJAX requests for loading more historical data
if (isset($_POST['action']) && $_POST['action'] === 'load_more_historical') {
    $offset_days = (int)($_POST['offset_days'] ?? 0);

    if ($offset_days >= 0) {
        $more_data = getKinesisDataPaginated($db_road, $db_nas_corporate, $offset_days, 'historical');

        header('Content-Type: application/json');
        echo json_encode([
            'success' => true,
            'data' => $more_data,
            'has_more' => count($more_data) === 3 // If we got exactly 3 records, there might be more
        ]);
    } else {
        header('Content-Type: application/json');
        echo json_encode(['success' => false, 'message' => 'Invalid parameters']);
    }
    exit;
}

// Handle AJAX requests for loading more future data
if (isset($_POST['action']) && $_POST['action'] === 'load_more_future') {
    $offset_days = (int)($_POST['offset_days'] ?? 0);

    if ($offset_days >= 0) {
        $more_data = getKinesisDataPaginated($db_road, $db_nas_corporate, $offset_days, 'future');

        header('Content-Type: application/json');
        echo json_encode([
            'success' => true,
            'data' => $more_data,
            'has_more' => count($more_data) === 3 // If we got exactly 3 records, there might be more
        ]);
    } else {
        header('Content-Type: application/json');
        echo json_encode(['success' => false, 'message' => 'Invalid parameters']);
    }
    exit;
}

// Handle AJAX requests for loading more historical arrivals data
if (isset($_POST['action']) && $_POST['action'] === 'load_more_historical_arrivals') {
    $offset_days = (int)($_POST['offset_days'] ?? 0);

    if ($offset_days >= 0) {
        $end_date = date('Y-m-d', strtotime('-' . (4 + $offset_days) . ' days'));
        $start_date = date('Y-m-d', strtotime('-' . (6 + $offset_days) . ' days'));

        $more_data = getUnloaderTransDataPaginated($db_port, $offset_days, 'historical');

        header('Content-Type: application/json');
        echo json_encode([
            'success' => true,
            'data' => $more_data,
            'has_more' => count($more_data) === 3 // If we got exactly 3 records, there might be more
        ]);
    } else {
        header('Content-Type: application/json');
        echo json_encode(['success' => false, 'message' => 'Invalid parameters']);
    }
    exit;
}

// Handle AJAX requests for loading more future arrivals data
if (isset($_POST['action']) && $_POST['action'] === 'load_more_future_arrivals') {
    $offset_days = (int)($_POST['offset_days'] ?? 0);

    if ($offset_days >= 0) {
        $more_data = getUnloaderTransDataPaginated($db_port, $offset_days, 'future');

        header('Content-Type: application/json');
        echo json_encode([
            'success' => true,
            'data' => $more_data,
            'has_more' => count($more_data) === 3 // If we got exactly 3 records, there might be more
        ]);
    } else {
        header('Content-Type: application/json');
        echo json_encode(['success' => false, 'message' => 'Invalid parameters']);
    }
    exit;
}


/**
 * Gets paginated kinesis matching data for historical or future dates
 * 
 * @param PDO $db_road Database connection
 * @param PDO $db_nas_corporate Database connection for breathalyzer data
 * @param int $offset_days Offset from the current range
 * @param string $type 'historical' or 'future'
 * @return array Combined data for the date range
 */
function getKinesisDataPaginated($db_road, $db_nas_corporate, $offset_days, $type)
{
    try {
        if ($type === 'historical') {
            // For historical: offset_days = 0 means days -4 to -6 (3 days before the current range)
            $end_date = date('Y-m-d', strtotime('-' . (4 + $offset_days) . ' days'));
            $start_date = date('Y-m-d', strtotime('-' . (6 + $offset_days) . ' days'));
        } else {
            // For future: offset_days = 0 means days +1 to +3 (3 days after the current range)
            $start_date = date('Y-m-d', strtotime('+' . (1 + $offset_days) . ' days'));
            $end_date = date('Y-m-d', strtotime('+' . (3 + $offset_days) . ' days'));
        }

        // Get kinesis matching data using stored procedure
        $kinesis_stmt = $db_road->prepare("CALL get_roster_kinesis_matches(?, ?)");
        $kinesis_stmt->execute([$start_date, $end_date]);
        $kinesis_data = $kinesis_stmt->fetchAll(PDO::FETCH_ASSOC);

        // Group kinesis data by date AND add breathalyzer data
        $daily_kinesis = groupKinesisDataByDate($kinesis_data, $db_nas_corporate);

        // Build response data for each date in range
        $response_data = [];
        $current_date = $start_date;

        while ($current_date <= $end_date) {
            $day_data = isset($daily_kinesis[$current_date]) ? $daily_kinesis[$current_date] : [
                'driver_count' => 0,
                'all_drivers' => [],
                'drivers' => []
            ];

            $response_data[] = [
                'date' => $current_date,
                'day_data' => $day_data
            ];

            $current_date = date('Y-m-d', strtotime($current_date . ' +1 day'));
        }

        return $response_data;
    } catch (PDOException $e) {
        return [];
    }
}


/**
 * Gets kinesis matching data for the specified date range (3 days ago to today)
 * 
 * @param PDO $db_road Database connection
 * @return array Array of kinesis matching records
 */
function getKinesisMatchingData($db_road)
{
    try {
        // Calculate date range: 3 days ago to today
        $start_date = date('Y-m-d', strtotime('-3 days'));
        $end_date = date('Y-m-d');

        $stmt = $db_road->prepare("CALL get_roster_kinesis_matches(?, ?)");
        $stmt->execute([$start_date, $end_date]);
        $results = $stmt->fetchAll(PDO::FETCH_ASSOC);

        $stmt->closeCursor(); // Close the cursor to free up the connection
        return $results;
    } catch (PDOException $e) {
        return [];
    } catch (Exception $e) {
        return [];
    }
}



/**
 * Batch fetch all breathalyzer results for multiple drivers in one query
 * 
 * @param PDO $db_nas_corporate Database connection
 * @param array $driver_data Array of [unique_key => ['pin' => pin, 'datetime' => datetime]] pairs
 * @return array Associative array keyed by "PIN_DATETIME" with test results
 */
function getBatchBreathalyzerResults($db_nas_corporate, $driver_data)
{
    if (empty($driver_data) || !$db_nas_corporate) {
        return [];
    }

    try {
        // Build UNION query for all drivers
        $union_parts = [];
        $params = [];
        $param_index = 0;
        
        foreach ($driver_data as $unique_key => $data) {
            $pin = $data['pin'] ?? '';
            $datetime = $data['datetime'] ?? '';
            
            if (empty($pin) || empty($datetime)) continue;
            
            $time_start = date('Y-m-d H:i:s', strtotime($datetime . ' -1 hour'));
            $time_end = date('Y-m-d H:i:s', strtotime($datetime . ' +1 hour'));
            
            $union_parts[] = "(SELECT :pin{$param_index} as search_pin, 
                                      :datetime{$param_index} as search_datetime,
                                      test_donor_id, 
                                      test_date_time, 
                                      test_result 
                               FROM alcolizer_results 
                               WHERE test_donor_id = :pin{$param_index} 
                               AND test_date_time BETWEEN :start{$param_index} AND :end{$param_index}
                               ORDER BY test_date_time ASC)";
            
            $params["pin{$param_index}"] = $pin;
            $params["datetime{$param_index}"] = $datetime;
            $params["start{$param_index}"] = $time_start;
            $params["end{$param_index}"] = $time_end;
            $param_index++;
        }
        
        if (empty($union_parts)) {
            return [];
        }
        
        $sql = implode(' UNION ALL ', $union_parts);
        $stmt = $db_nas_corporate->prepare($sql);
        $stmt->execute($params);
        $results = $stmt->fetchAll(PDO::FETCH_ASSOC);
        
        // Group results by PIN_DATETIME key
        $grouped = [];
        foreach ($results as $row) {
            $key = $row['search_pin'] . '_' . $row['search_datetime'];
            if (!isset($grouped[$key])) {
                $grouped[$key] = [];
            }
            
            $status = 'grey';
            if ($row['test_result'] === '0.000 g/210L BrAC') {
                $status = 'green';
            } elseif (!empty($row['test_result'])) {
                $status = 'red';
            }
            
            $grouped[$key][] = [
                'result' => $row['test_result'],
                'time' => $row['test_date_time'],
                'status' => $status
            ];
        }
        
        return $grouped;
    } catch (PDOException $e) {
        error_log("Batch breathalyzer query error: " . $e->getMessage());
        return [];
    }
}

/**
 * Groups kinesis matching data by date and adds breathalyzer results
 * 
 * @param array $kinesis_data Array of kinesis matching records
 * @param PDO $db_nas_corporate Database connection for breathalyzer data
 * @return array Array of daily data with driver counts
 */
function groupKinesisDataByDate($kinesis_data, $db_nas_corporate = null)
{
    $daily_data = [];

    // OPTIMIZATION: Batch fetch all breathalyzer results in ONE query
    $breatho_results = [];
    if ($db_nas_corporate) {
        $driver_lookup = [];
        foreach ($kinesis_data as $record) {
            $pin = $record['mtdata_pin'] ?? '';
            $datetime = $record['rostered_date'] . ' ' . ($record['time'] ?? '00:00:00');
            if (!empty($pin)) {
                // Use unique key: PIN_DATETIME to handle same driver on different days/times
                $unique_key = $pin . '_' . $datetime;
                $driver_lookup[$unique_key] = ['pin' => $pin, 'datetime' => $datetime];
            }
        }
        
        $batch_start = microtime(true);
        $breatho_results = getBatchBreathalyzerResults($db_nas_corporate, $driver_lookup);
        $batch_time = round((microtime(true) - $batch_start) * 1000, 2);
        error_log("PERF: Batch breathalyzer query for " . count($driver_lookup) . " driver-datetime combinations took {$batch_time}ms");
    }

    foreach ($kinesis_data as $record) {
        $date = $record['rostered_date'];

        if (!isset($daily_data[$date])) {
            $daily_data[$date] = [
                'date' => $date,
                'drivers' => [],
                'driver_count' => 0,
                'all_drivers' => [] // Store all drivers for expandable view
            ];
        }

        // Add breathalyzer data from batch results
        if ($db_nas_corporate) {
            $mtdata_pin = $record['mtdata_pin'] ?? '';
            $roster_datetime = $record['rostered_date'] . ' ' . ($record['time'] ?? '00:00:00');
            $lookup_key = $mtdata_pin . '_' . $roster_datetime;
            
            $tests = $breatho_results[$lookup_key] ?? [];
            $record['breatho_tests'] = $tests;
            
            // For backward compatibility and tooltip, create summary
            if (!empty($tests)) {
                $results_text = [];
                foreach ($tests as $test) {
                    $time = date('H:i', strtotime($test['time']));
                    $results_text[] = $time . ': ' . $test['result'];
                }
                $record['breatho_result'] = implode(' | ', $results_text);
            } else {
                $record['breatho_result'] = null;
            }
        }

        // Store all drivers for expandable view
        $daily_data[$date]['all_drivers'][] = $record;
        $daily_data[$date]['drivers'][] = $record;
        $daily_data[$date]['driver_count']++;
    }

    return $daily_data;
}

/**
 * Gets paginated unloader transaction data for historical or future dates
 * 
 * @param PDO $db_port Database connection (fp_reporting database)
 * @param int $offset_days Number of days to offset
 * @param string $type 'historical' or 'future'
 * @return array Combined data for the date range
 */
function getUnloaderTransDataPaginated($db_port, $offset_days, $type)
{
    try {
        if ($type === 'historical') {
            // For historical: offset_days = 0 means days -4 to -6 (3 days before the current range)
            $end_date = date('Y-m-d', strtotime('-' . (4 + $offset_days) . ' days'));
            $start_date = date('Y-m-d', strtotime('-' . (6 + $offset_days) . ' days'));
        } else {
            // For future: offset_days = 0 means days +1 to +3 (3 days after the current range)
            $start_date = date('Y-m-d', strtotime('+' . (1 + $offset_days) . ' days'));
            $end_date = date('Y-m-d', strtotime('+' . (3 + $offset_days) . ' days'));
        }

        // Get unloader transaction data using stored procedure
        $unloader_stmt = $db_port->prepare("CALL get_unloader_trans(?, ?)");
        $unloader_stmt->execute([$start_date, $end_date]);
        $unloader_data = $unloader_stmt->fetchAll(PDO::FETCH_ASSOC);
        $unloader_stmt->closeCursor(); // Close cursor before next query

        // Get shed5 transaction data using stored procedure
        $shed5_stmt = $db_port->prepare("CALL get_shed5_trans(?, ?)");
        $shed5_stmt->execute([$start_date, $end_date]);
        $shed5_data = $shed5_stmt->fetchAll(PDO::FETCH_ASSOC);
        $shed5_stmt->closeCursor(); // Close cursor after query

        // Group unloader data by date
        $daily_unloader = [];
        foreach ($unloader_data as $record) {
            // Extract date from trans_date_time_in (Unloader In Date Time)
            $date = date('Y-m-d', strtotime($record['trans_date_time_in']));
            if (!isset($daily_unloader[$date])) {
                $daily_unloader[$date] = [
                    'date' => $date,
                    'transactions' => [],
                    'transaction_count' => 0,
                    'all_transactions' => []
                ];
            }

            $daily_unloader[$date]['all_transactions'][] = $record;
            $daily_unloader[$date]['transactions'][] = $record;
            $daily_unloader[$date]['transaction_count']++;
        }

        // Group shed5 data by date
        $daily_shed5 = [];
        foreach ($shed5_data as $record) {
            // Extract date from trans_date_time_in (Shed5 In Date Time)
            $date = date('Y-m-d', strtotime($record['trans_date_time_in']));
            if (!isset($daily_shed5[$date])) {
                $daily_shed5[$date] = [
                    'date' => $date,
                    'transactions' => [],
                    'transaction_count' => 0,
                    'all_transactions' => []
                ];
            }

            $daily_shed5[$date]['all_transactions'][] = $record;
            $daily_shed5[$date]['transactions'][] = $record;
            $daily_shed5[$date]['transaction_count']++;
        }

        // Build response data for each date in range
        $response_data = [];
        $current_date = $start_date;

        while ($current_date <= $end_date) {
            $day_data = isset($daily_unloader[$current_date]) ? $daily_unloader[$current_date] : [
                'transaction_count' => 0,
                'all_transactions' => [],
                'transactions' => []
            ];

            $shed5_day_data = isset($daily_shed5[$current_date]) ? $daily_shed5[$current_date] : [
                'transaction_count' => 0,
                'all_transactions' => [],
                'transactions' => []
            ];

            // Calculate metrics for this day
            $total_arrivals = $day_data['transaction_count'];
            $avg_wait_time = calculateAverageWaitTime($day_data['all_transactions']);
            $avg_unload_time = calculateAverageUnloadTime($day_data['all_transactions']);
            $flow_metrics = calculateFlowScore($day_data['all_transactions']);

            $response_data[] = [
                'date' => $current_date,
                'total_arrivals' => $total_arrivals,
                'avg_wait_time' => $avg_wait_time,
                'avg_unload_time' => $avg_unload_time,
                'flow_metrics' => $flow_metrics,
                'day_data' => $day_data,
                'shed5_data' => $shed5_day_data
            ];

            $current_date = date('Y-m-d', strtotime($current_date . ' +1 day'));
        }

        return $response_data;
    } catch (PDOException $e) {
        return [];
    }
}

/**
 * Gets unloader transaction data for the specified date range (3 days ago to today)
 * 
 * @param PDO $db_port Database connection (fp_reporting database)
 * @return array Array of unloader transaction records
 */
function getUnloaderTransData($db_port)
{
    try {
        // Calculate date range: 3 days ago to today
        $start_date = date('Y-m-d', strtotime('-3 days'));
        $end_date = date('Y-m-d');

        $stmt = $db_port->prepare("CALL get_unloader_trans(?, ?)");
        $stmt->execute([$start_date, $end_date]);
        $unloader_results = $stmt->fetchAll(PDO::FETCH_ASSOC);

        $stmt->closeCursor(); // Close the cursor to free up the connection

        // Get shed5 transaction data
        $shed5_stmt = $db_port->prepare("CALL get_shed5_trans(?, ?)");
        $shed5_stmt->execute([$start_date, $end_date]);
        $shed5_results = $shed5_stmt->fetchAll(PDO::FETCH_ASSOC);
        $shed5_stmt->closeCursor();

        return [
            'unloader_data' => $unloader_results,
            'shed5_data' => $shed5_results
        ];
    } catch (PDOException $e) {
        return [];
    } catch (Exception $e) {
        return [];
    }
}

/**
 * Groups unloader and shed5 transaction data by date
 * 
 * @param array $transaction_data Array containing unloader_data and shed5_data
 * @return array Array of daily data with transaction counts for both types
 */
function groupUnloaderDataByDate($transaction_data)
{
    $daily_data = [];

    // Handle the case where data is returned as array with unloader_data and shed5_data keys
    $unloader_data = isset($transaction_data['unloader_data']) ? $transaction_data['unloader_data'] : $transaction_data;
    $shed5_data = isset($transaction_data['shed5_data']) ? $transaction_data['shed5_data'] : [];

    // Process unloader data
    foreach ($unloader_data as $record) {
        // Extract date from trans_date_time_in (Unloader In Date Time)
        $date = date('Y-m-d', strtotime($record['trans_date_time_in']));

        if (!isset($daily_data[$date])) {
            $daily_data[$date] = [
                'date' => $date,
                'transactions' => [],
                'transaction_count' => 0,
                'all_transactions' => [], // Store all unloader transactions for expandable view
                'shed5_transactions' => [] // Store all shed5 transactions for expandable view
            ];
        }

        // Store all transactions for expandable view
        $daily_data[$date]['all_transactions'][] = $record;
        $daily_data[$date]['transactions'][] = $record;
        $daily_data[$date]['transaction_count']++;
    }

    // Process shed5 data
    foreach ($shed5_data as $record) {
        // Extract date from trans_date_time_in (Shed5 In Date Time)
        $date = date('Y-m-d', strtotime($record['trans_date_time_in']));

        if (!isset($daily_data[$date])) {
            $daily_data[$date] = [
                'date' => $date,
                'transactions' => [],
                'transaction_count' => 0,
                'all_transactions' => [], // Store all unloader transactions for expandable view
                'shed5_transactions' => [] // Store all shed5 transactions for expandable view
            ];
        }

        // Store shed5 transactions separately
        $daily_data[$date]['shed5_transactions'][] = $record;
    }

    return $daily_data;
}

/**
 * Gets color class for truck based on mine site and product
 * 
 * @param string $mine_site Mine site name
 * @param string $product Product type
 * @return string CSS class name for color coding
 */
function getTruckColorClass($mine_site, $product)
{
    // Normalize mine site name (remove spaces, convert to lowercase)
    $normalized_mine_site = strtolower(str_replace([' ', '-'], '-', $mine_site));

    // Normalize product name (convert to lowercase, replace spaces)
    $normalized_product = strtolower(str_replace(' ', '-', $product));

    // Generate class name
    $class_name = 'truck-' . $normalized_mine_site . '-' . $normalized_product;

    return $class_name;
}

/**
 * Gets background color for truck row based on mine site and product
 * 
 * @param string $mine_site Mine site name
 * @param string $product Product type
 * @return string CSS background color
 */
function getTruckRowColor($mine_site, $product)
{
    $color_map = [
        'iron-ridge-hg-lump' => '#147AF3',
        'iron-ridge-hg-fines' => '#94C5FF',
        'shine-hg-fines' => '#FF5370',
        'shine-hg-lump' => '#FF9EB3',
        'shine-lg-lump' => '#FFD76D',
        'shine-lg-fines' => '#FFEBB3',
        'beebyn-w11-hg-fines' => '#2BCD72',
        'beebyn-w11-hg-lump' => '#95E6B8',
        'beebyn-w11-lg-fines' => '#4b53bb',
        'beebyn-w11-lg-lump' => '#929bdd'
    ];

    // Normalize mine site and product
    $normalized_mine_site = strtolower(str_replace([' ', '-'], '-', $mine_site));
    $normalized_product = strtolower(str_replace(' ', '-', $product));
    $key = $normalized_mine_site . '-' . $normalized_product;

    return isset($color_map[$key]) ? $color_map[$key] : '#3C3C3C'; // Default gray for unknown combinations
}

/**
 * Gets badge class for wait time based on duration
 * 
 * @param string $wait_time Wait time string (e.g., "5m", "12m", "2h 30m")
 * @return string CSS badge class
 */
function getWaitTimeBadgeClass($wait_time)
{
    if (empty($wait_time) || $wait_time === '-' || $wait_time === 'N/A') {
        return 'bg-gray-600 text-white px-2 py-1 rounded text-xs font-medium';
    }

    // Extract minutes from wait time string
    $minutes = 0;

    // Handle time format like "00:05:30" (HH:MM:SS)
    if (preg_match('/^(\d{1,2}):(\d{2}):(\d{2})$/', $wait_time, $matches)) {
        // Format: "00:05:30" (hours:minutes:seconds)
        $hours = (int)$matches[1];
        $mins = (int)$matches[2];
        $seconds = (int)$matches[3];
        $minutes = ($hours * 60) + $mins + ($seconds >= 30 ? 1 : 0); // Round up if 30+ seconds
    }
    // Handle time format like "05:30" (MM:SS)
    elseif (preg_match('/^(\d{1,2}):(\d{2})$/', $wait_time, $matches)) {
        // Format: "05:30" (minutes:seconds)
        $mins = (int)$matches[1];
        $seconds = (int)$matches[2];
        $minutes = $mins + ($seconds >= 30 ? 1 : 0); // Round up if 30+ seconds
    }
    // Handle different text formats: "5m", "2h 30m", "90m", etc.
    elseif (preg_match('/(\d+)h\s*(\d+)m/', $wait_time, $matches)) {
        // Format: "2h 30m"
        $minutes = ($matches[1] * 60) + $matches[2];
    } elseif (preg_match('/(\d+)h/', $wait_time, $matches)) {
        // Format: "2h"
        $minutes = $matches[1] * 60;
    } elseif (preg_match('/(\d+)m/', $wait_time, $matches)) {
        // Format: "30m"
        $minutes = $matches[1];
    } elseif (is_numeric($wait_time)) {
        // Assume it's already in minutes
        $minutes = (int)$wait_time;
    }

    // Determine badge class based on minutes
    if ($minutes <= 4) {
        return 'bg-green-600 text-white px-2 py-1 rounded text-xs font-medium';
    } elseif ($minutes <= 7) {
        return 'bg-yellow-600 text-white px-2 py-1 rounded text-xs font-medium';
    } else {
        return 'bg-red-600 text-white px-2 py-1 rounded text-xs font-medium';
    }
}

/**
 * Calculates the average wait time from an array of transactions
 * 
 * @param array $transactions Array of transaction records
 * @return string Average wait time in MM:SS format or "N/A"
 */
function calculateAverageWaitTime($transactions)
{
    if (empty($transactions)) {
        return "N/A";
    }

    $total_minutes = 0;
    $valid_count = 0;

    foreach ($transactions as $transaction) {
        $wait_time = isset($transaction['wait_time']) ? $transaction['wait_time'] : null;

        if (empty($wait_time) || $wait_time === '-' || $wait_time === 'N/A') {
            continue;
        }

        // Parse wait time to minutes (reuse logic from badge function)
        $minutes = 0;
        if (preg_match('/^(\d{1,2}):(\d{2}):(\d{2})$/', $wait_time, $matches)) {
            $hours = (int)$matches[1];
            $mins = (int)$matches[2];
            $seconds = (int)$matches[3];
            $minutes = ($hours * 60) + $mins + ($seconds >= 30 ? 1 : 0);
        } elseif (preg_match('/^(\d{1,2}):(\d{2})$/', $wait_time, $matches)) {
            $mins = (int)$matches[1];
            $seconds = (int)$matches[2];
            $minutes = $mins + ($seconds >= 30 ? 1 : 0);
        } elseif (is_numeric($wait_time)) {
            $minutes = (int)$wait_time;
        }

        if ($minutes > 0) {
            $total_minutes += $minutes;
            $valid_count++;
        }
    }

    if ($valid_count === 0) {
        return "N/A";
    }

    $avg_minutes = round($total_minutes / $valid_count);
    return sprintf("%02d:%02d", floor($avg_minutes / 60), $avg_minutes % 60);
}

/**
 * Calculates the Flow Score based on gap consistency, switch rate, and longest streak
 * 
 * @param array $transactions Array of transaction records sorted by slip lane time
 * @return array Array containing flow_score, gap_cv, switch_rate, longest_streak
 */
function calculateFlowScore($transactions)
{
    if (empty($transactions) || count($transactions) < 2) {
        return [
            'flow_score' => 'N/A',
            'gap_cv' => 'N/A',
            'switch_rate' => 'N/A',
            'longest_streak' => 'N/A'
        ];
    }

    // Sort transactions by unloader in time (trans_date_time_in)
    $sorted_transactions = $transactions;
    usort($sorted_transactions, function ($a, $b) {
        $time_a = $a['trans_date_time_in'] ?? '';
        $time_b = $b['trans_date_time_in'] ?? '';
        return strtotime($time_a) <=> strtotime($time_b);
    });

    // Calculate gaps between trucks (prefer slip lane time, fallback to unloader in time)
    $gaps = [];
    for ($i = 1; $i < count($sorted_transactions); $i++) {
        // Use slip lane time if available, otherwise fall back to unloader in time
        $prev_time = $sorted_transactions[$i - 1]['trans_date_time_slip_lane'] ?? $sorted_transactions[$i - 1]['trans_date_time_in'] ?? null;
        $curr_time = $sorted_transactions[$i]['trans_date_time_slip_lane'] ?? $sorted_transactions[$i]['trans_date_time_in'] ?? null;

        if ($prev_time && $curr_time) {
            $gap_seconds = strtotime($curr_time) - strtotime($prev_time);
            $gap_minutes = $gap_seconds / 60;

            // Treat negative gaps as 0 (timing discrepancies)
            if ($gap_minutes < 0) {
                $gap_minutes = 0;
            }

            $gaps[] = $gap_minutes;
        }
    }

    if (empty($gaps)) {
        return [
            'flow_score' => 'N/A',
            'gap_cv' => 'N/A',
            'switch_rate' => 'N/A',
            'longest_streak' => 'N/A'
        ];
    }

    // Step 1: Ideal Gap (IG) = MAX(8, AVERAGE(all gaps))
    $avg_gap = array_sum($gaps) / count($gaps);
    $ideal_gap = max(8, $avg_gap);

    // Step 2: Gap CV = StdDevGap ÷ IG
    $gap_variance = 0;
    foreach ($gaps as $gap) {
        $gap_variance += pow($gap - $avg_gap, 2);
    }
    $gap_std_dev = sqrt($gap_variance / count($gaps));
    $gap_cv = $gap_std_dev / $ideal_gap;

    // Step 3: CV_Score = 1 – MIN(GapCV / 0.30, 1)
    $cv_score = 1 - min($gap_cv / 0.30, 1);

    // Calculate Switch Rate (based on product AND mine site combination)
    $switches = 0;
    for ($i = 1; $i < count($sorted_transactions); $i++) {
        $prev_product = $sorted_transactions[$i - 1]['trans_product'] ?? '';
        $prev_mine_site = $sorted_transactions[$i - 1]['mine_site_name'] ?? '';
        $curr_product = $sorted_transactions[$i]['trans_product'] ?? '';
        $curr_mine_site = $sorted_transactions[$i]['mine_site_name'] ?? '';

        // A switch occurs when either product OR mine site changes
        if ($prev_product !== $curr_product || $prev_mine_site !== $curr_mine_site) {
            $switches++;
        }
    }
    $switch_rate = $switches / count($sorted_transactions);

    // Calculate Longest Streak (based on same product AND mine site combination)
    $longest_streak = 1;
    $current_streak = 1;
    $current_product = $sorted_transactions[0]['trans_product'] ?? '';
    $current_mine_site = $sorted_transactions[0]['mine_site_name'] ?? '';

    for ($i = 1; $i < count($sorted_transactions); $i++) {
        $product = $sorted_transactions[$i]['trans_product'] ?? '';
        $mine_site = $sorted_transactions[$i]['mine_site_name'] ?? '';

        // Streak continues only if BOTH product AND mine site are the same
        if ($product === $current_product && $mine_site === $current_mine_site) {
            $current_streak++;
        } else {
            $longest_streak = max($longest_streak, $current_streak);
            $current_streak = 1;
            $current_product = $product;
            $current_mine_site = $mine_site;
        }
    }
    $longest_streak = max($longest_streak, $current_streak);

    // Step 4: Flow Score calculation
    $flow_score = (0.40 * $cv_score) +
        (0.30 * (1 - $switch_rate)) +
        (0.30 * (min($longest_streak, 10) / 10));

    return [
        'flow_score' => round($flow_score * 100, 1), // Convert to percentage
        'gap_cv' => round($gap_cv * 100, 1), // Convert to percentage
        'switch_rate' => round($switch_rate * 100, 1), // Convert to percentage
        'longest_streak' => $longest_streak
    ];
}


/**
 * Calculates the average unload time from transaction records
 * 
 * @param array $transactions Array of transaction records
 * @return string Average unload time in HH:MM format or "N/A" if no valid data
 */
function calculateAverageUnloadTime($transactions)
{
    if (empty($transactions)) {
        return "N/A";
    }

    $total_minutes = 0;
    $valid_count = 0;

    foreach ($transactions as $transaction) {
        $unload_time = $transaction['unload_time'] ?? null;

        if ($unload_time && $unload_time !== '-' && !empty(trim($unload_time))) {
            // Parse time in HH:MM:SS or HH:MM format
            $time_parts = explode(':', $unload_time);
            if (count($time_parts) >= 2) {
                $hours = (int)$time_parts[0];
                $minutes = (int)$time_parts[1];
                $total_minutes += ($hours * 60) + $minutes;
                $valid_count++;
            }
        }
    }

    if ($valid_count === 0) {
        return "N/A";
    }

    $avg_minutes = round($total_minutes / $valid_count);
    return sprintf("%02d:%02d", floor($avg_minutes / 60), $avg_minutes % 60);
}

/**
 * Helper function to calculate average time difference from array of time strings
 * 
 * @param array $time_diffs Array of time difference strings (HH:MM:SS format)
 * @return string Average time difference in HH:MM format
 */
function calculateAverageTimeDiff($time_diffs)
{
    $total_minutes = 0;
    $count = 0;

    foreach ($time_diffs as $time_diff) {
        $minutes = parseTimeToMinutes($time_diff);
        if ($minutes !== null) {
            $total_minutes += $minutes;
            $count++;
        }
    }

    if ($count === 0) return '-';

    $avg_minutes = round($total_minutes / $count);
    $hours = floor($avg_minutes / 60);
    $minutes = $avg_minutes % 60;

    return sprintf('%02d:%02d', $hours, $minutes);
}

/**
 * Helper function to parse time string to minutes
 * 
 * @param string $time_str Time string in HH:MM:SS or HH:MM format
 * @return int|null Minutes as integer, null if invalid
 */
function parseTimeToMinutes($time_str)
{
    if (empty($time_str) || $time_str === '-') return null;

    $parts = explode(':', $time_str);
    if (count($parts) >= 2) {
        $hours = (int)$parts[0];
        $minutes = (int)$parts[1];
        return ($hours * 60) + $minutes;
    }

    return null;
}

/**
 * Calculate average time from an array of time strings
 * 
 * @param array $times Array of time strings in HH:MM or MM:SS format
 * @return string Average time in HH:MM format or "N/A" if no valid data
 */
function calculateAverageTime($times)
{
    if (empty($times)) {
        return "N/A";
    }

    $total_minutes = 0;
    $valid_count = 0;

    foreach ($times as $time) {
        if (empty($time) || $time === '-' || $time === 'N/A') {
            continue;
        }

        $parts = explode(':', $time);
        if (count($parts) >= 2) {
            $hours = (int)$parts[0];
            $minutes = (int)$parts[1];
            $total_minutes += ($hours * 60) + $minutes;
            $valid_count++;
        }
    }

    if ($valid_count === 0) {
        return "N/A";
    }

    $avg_minutes = round($total_minutes / $valid_count);
    $hours = floor($avg_minutes / 60);
    $minutes = $avg_minutes % 60;

    return sprintf('%02d:%02d', $hours, $minutes);
}

/**
 * Gets breathalyzer results for a driver based on mtdata_pin and roster date/time
 * Returns multiple results if driver had retests (common after non-zero initial result)
 * 
 * @param PDO $db_nas_corporate Database connection to newhaul-corporate
 * @param string $mtdata_pin Driver's MTData PIN
 * @param string $roster_date_time Roster date and time (YYYY-MM-DD HH:MM:SS)
 * @return array Array with 'tests' array containing multiple test results
 */
function getBreathalyzerResult($db_nas_corporate, $mtdata_pin, $roster_date_time)
{
    // DEBUG: Track function calls
    static $debug_call_count = 0;
    $debug_call_count++;
    $is_debug = ($debug_call_count <= 5); // Only debug first 5 calls
    
    if (empty($mtdata_pin) || empty($roster_date_time)) {
        if ($is_debug) {
            error_log("BREATHO DEBUG #$debug_call_count: Empty mtdata_pin or roster_date_time");
        }
        return ['tests' => []];
    }

    try {
        // Query to find all breathalyzer results within 1 hour +/- of roster time
        // Order by test time to show chronological sequence
        $stmt = $db_nas_corporate->prepare("
            SELECT test_result, test_date_time
            FROM alcolizer_results
            WHERE test_donor_id = :mtdata_pin
            AND test_date_time BETWEEN 
                DATE_SUB(:roster_time, INTERVAL 1 HOUR) 
                AND DATE_ADD(:roster_time, INTERVAL 1 HOUR)
            ORDER BY test_date_time ASC
        ");
        
        if ($is_debug) {
            error_log("BREATHO DEBUG #$debug_call_count: Querying for PIN='$mtdata_pin', DateTime='$roster_date_time'");
            error_log("BREATHO DEBUG #$debug_call_count: Time window: " . date('Y-m-d H:i:s', strtotime($roster_date_time) - 3600) . " to " . date('Y-m-d H:i:s', strtotime($roster_date_time) + 3600));
        }
        
        $stmt->execute([
            ':mtdata_pin' => $mtdata_pin,
            ':roster_time' => $roster_date_time
        ]);
        
        $results = $stmt->fetchAll(PDO::FETCH_ASSOC);
        
        if ($is_debug) {
            error_log("BREATHO DEBUG #$debug_call_count: Found " . count($results) . " results");
            if (!empty($results)) {
                foreach ($results as $idx => $r) {
                    error_log("BREATHO DEBUG #$debug_call_count:   Result " . ($idx+1) . ": " . $r['test_result'] . " at " . $r['test_date_time']);
                }
            }
        }
        
        if (!empty($results)) {
            $tests = [];
            foreach ($results as $result) {
                $test_result = $result['test_result'];
                
                // Determine status based on result
                $status = 'grey';
                if (preg_match('/^0\.000/', $test_result)) {
                    $status = 'green';
                } else {
                    $status = 'red';
                }
                
                $tests[] = [
                    'status' => $status,
                    'result' => $test_result,
                    'time' => $result['test_date_time']
                ];
            }
            
            return ['tests' => $tests];
        }
        
        return ['tests' => []];
        
    } catch (PDOException $e) {
        error_log("Breathalyzer query error: " . $e->getMessage());
        return ['tests' => []];
    }
}

/**
 * Calculate OTDR breakdown for a specific shift filter
 * 
 * @param array $drivers Array of driver records
 * @param string|null $shift_filter Shift to filter by (e.g., 'DS', 'NS') or null for all
 * @return array Array containing [breakdown_array, valid_matches_count]
 */
function calculateOTDRBreakdown($drivers, $shift_filter = null)
{
    $otdr_breakdown = [
        '0-5' => 0,     // 0-5 minutes
        '5-10' => 0,    // 5-10 minutes  
        '10+' => 0      // 10+ minutes
    ];

    $valid_matches = 0;

    foreach ($drivers as $driver) {
        // Filter by shift if specified
        if ($shift_filter && strtoupper(trim($driver['shift'] ?? '')) !== $shift_filter) {
            continue;
        }

        $best_match = $driver['difference_best_match'] ?? '';

        if ($best_match && $best_match !== '-' && $best_match !== '' && $best_match !== 'could not match') {
            $valid_matches++;

            // Parse time difference
            $time_parts = explode(':', $best_match);
            $total_minutes = 0;

            if (count($time_parts) == 3) {
                $total_minutes = ($time_parts[0] * 60) + $time_parts[1] + ($time_parts[2] / 60);
            } elseif (count($time_parts) == 2) {
                $total_minutes = $time_parts[0] + ($time_parts[1] / 60);
            }

            // Categorize into distinct time ranges
            if ($total_minutes <= 5) {
                $otdr_breakdown['0-5']++;
            } elseif ($total_minutes <= 10) {
                $otdr_breakdown['5-10']++;
            } else {
                $otdr_breakdown['10+']++;
            }
        }
    }

    return [$otdr_breakdown, $valid_matches];
}

/**
 * Render OTDR table for a specific shift type
 * 
 * @param string $title Table title
 * @param array $otdr_breakdown Breakdown array
 * @param int $valid_matches Number of valid matches
 * @param string $formatted_date Formatted date string
 * @param string $otdr_badge_class Badge class (unused, calculated internally)
 */
function renderOTDRTable($title, $otdr_breakdown, $valid_matches, $formatted_date, $otdr_badge_class = '')
{
    $ranges = [
        ['0-5', '0-5m', 'bg-green-600'],
        ['5-10', '5-10m', 'bg-yellow-600'],
        ['10+', '10+', 'bg-red-600']
    ];

    echo '<div class="flex-1 max-w-xs">';
    echo '<table class="w-full text-sm border border-gray-600">';
    echo '<thead>';
    echo '<tr class="bg-gray-700">';
    echo '<th class="px-3 py-2 text-center text-white font-medium border-b border-r border-gray-600" colspan="3">';
    echo $title . '<br>';
    echo '<span class="text-xs text-gray-300">' . $formatted_date . '</span>';
    echo '</th>';
    echo '</tr>';
    echo '</thead>';
    echo '<tbody>';

    foreach ($ranges as $range) {
        $key = $range[0];
        $label = $range[1];
        $bg_class = $range[2];
        $count = $otdr_breakdown[$key];
        $percentage = $valid_matches > 0 ? round(($count / $valid_matches) * 100) : 0;

        echo '<tr class="border-b border-gray-600">';
        echo '<td class="px-3 py-1 text-center text-white font-medium border-r border-gray-600 ' . $bg_class . '">';
        echo $label;
        echo '</td>';
        echo '<td class="px-3 py-1 text-center text-white font-medium border-r border-gray-600">';
        echo $count;
        echo '</td>';
        echo '<td class="px-3 py-1 text-center text-white font-medium">';
        echo $percentage . '%';
        echo '</td>';
        echo '</tr>';
    }

    $total_otdr = $valid_matches > 0 ? round((($otdr_breakdown['0-5'] + $otdr_breakdown['5-10']) / $valid_matches) * 100) : 0;

    // Determine badge class for this specific breakdown
    $badge_class = 'bg-gray-600'; // default
    if ($valid_matches > 0) {
        if ($total_otdr >= 90) {
            $badge_class = 'bg-green-600';
        } elseif ($total_otdr >= 80) {
            $badge_class = 'bg-yellow-600';
        } else {
            $badge_class = 'bg-red-600';
        }
    }

    echo '<tr class="bg-gray-700 font-medium">';
    echo '<td class="px-3 py-2 text-center text-white border-r border-gray-600">Total</td>';
    echo '<td class="px-3 py-2 text-center text-white border-r border-gray-600">' . $valid_matches . '</td>';
    echo '<td class="px-3 py-2 text-center text-white">';
    echo '<span class="' . $badge_class . ' text-white px-2 py-1 rounded text-xs font-medium">' . $total_otdr . '%</span>';
    echo '</td>';
    echo '</tr>';
    echo '</tbody>';
    echo '</table>';
    echo '</div>';
}

// Get kinesis matching data
logPerformance("Before getKinesisMatchingData");
$kinesis_data = getKinesisMatchingData($db_road);
logPerformance("After getKinesisMatchingData - got " . count($kinesis_data) . " records");

logPerformance("Before groupKinesisDataByDate");
$daily_kinesis_data = groupKinesisDataByDate($kinesis_data, $db_nas_corporate);
logPerformance("After groupKinesisDataByDate");

// DEBUG: Show breathalyzer data for first 5 drivers of today
$today = date('Y-m-d');
if (isset($daily_kinesis_data[$today]) && !empty($daily_kinesis_data[$today]['all_drivers'])) {
    echo "<!-- BREATHALYZER DEBUG FOR TODAY ($today) -->\n";
    echo "<!-- ========================================= -->\n";
    $debug_count = 0;
    foreach ($daily_kinesis_data[$today]['all_drivers'] as $driver) {
        if ($debug_count >= 5) break;
        $debug_count++;
        
        echo "<!-- Driver #$debug_count: " . htmlspecialchars($driver['driver_name']) . " -->\n";
        
        // DEBUG: Show ALL available fields for first driver
        if ($debug_count === 1) {
            echo "<!--   ALL AVAILABLE FIELDS: -->\n";
            foreach ($driver as $key => $value) {
                if (is_array($value)) {
                    echo "<!--     $key: [ARRAY with " . count($value) . " items] -->\n";
                } else {
                    echo "<!--     $key: " . htmlspecialchars($value ?? 'NULL') . " -->\n";
                }
            }
            echo "<!--   END OF FIELDS -->\n";
        }
        
        echo "<!--   MTData PIN: " . htmlspecialchars($driver['mtdata_pin'] ?? 'NOT SET') . " -->\n";
        echo "<!--   Roster Date: " . htmlspecialchars($driver['rostered_date']) . " -->\n";
        echo "<!--   Roster Time: " . htmlspecialchars($driver['time'] ?? 'NOT SET') . " -->\n";
        echo "<!--   Roster DateTime: " . htmlspecialchars($driver['rostered_date'] . ' ' . ($driver['time'] ?? '00:00:00')) . " -->\n";
        
        if (isset($driver['breatho_tests'])) {
            echo "<!--   Breatho Tests Found: " . count($driver['breatho_tests']) . " -->\n";
            foreach ($driver['breatho_tests'] as $idx => $test) {
                echo "<!--     Test " . ($idx + 1) . ": " . htmlspecialchars($test['result']) . " at " . htmlspecialchars($test['time']) . " (Status: " . $test['status'] . ") -->\n";
            }
        } else {
            echo "<!--   Breatho Tests: NOT SET -->\n";
        }
        
        if (isset($driver['breatho_result'])) {
            echo "<!--   Breatho Result Summary: " . htmlspecialchars($driver['breatho_result']) . " -->\n";
        } else {
            echo "<!--   Breatho Result Summary: NULL -->\n";
        }
        echo "<!-- -->\n";
    }
    echo "<!-- ========================================= -->\n\n";
}

// Get unloader transaction data
logPerformance("Before getUnloaderTransData");
$unloader_data = getUnloaderTransData($db_port);
logPerformance("After getUnloaderTransData - got " . count($unloader_data) . " records");

logPerformance("Before groupUnloaderDataByDate");
$daily_unloader_data = groupUnloaderDataByDate($unloader_data);
logPerformance("After groupUnloaderDataByDate");



$today = date('Y-m-d');

// Calculate overall statistics
$total_drivers = count($kinesis_data);
$todays_shifts = count(array_filter($kinesis_data, function ($record) use ($today) {
    return $record['rostered_date'] === $today;
}));
$total_records = count($kinesis_data);
$total_days = count($daily_kinesis_data);
$avg_drivers_per_day = $total_days > 0 ? round($total_drivers / $total_days, 1) : 0;

logPerformance("Data processing complete, starting HTML render");
logPerformance("Total script execution", $script_start);
?>

<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Road Supervisors Scheduling Dashboard - Newhaul</title>
    <link rel="icon" type="image/png" href="newhaul_icon.ico">
    <link rel="stylesheet" href="newtech_bigscreen.css">

    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        tailwind.config = {
            theme: {
                extend: {
                    colors: {
                        primary: {
                            50: '#e6f0fc',
                            100: '#cce1f9',
                            500: '#0B65C6',
                            600: '#0A56A9',
                            700: '#094A92'
                        },
                        secondary: {
                            500: '#38EAEA'
                        },
                        success: {
                            50: '#e6f9ef',
                            500: '#2BCD72',
                            700: '#1E9050'
                        },
                        warning: {
                            50: '#fff9e6',
                            500: '#FFD76D',
                            700: '#E6B94F'
                        },
                        danger: {
                            50: '#feeaee',
                            500: '#FF5370',
                            700: '#E63E57'
                        },
                        accent: {
                            50: '#e6fffc',
                            100: '#b3fff7',
                            500: '#64FFDA',
                            600: '#4dd8b8',
                            700: '#26a69a'
                        }
                    },
                    backgroundColor: {
                        dark: '#0A192F',
                        card: '#112240'
                    },
                    textColor: {
                        primary: '#E2E8F0',
                        secondary: '#94A3B8'
                    }
                }
            }
        }
    </script>

    <!-- Google Fonts -->
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    
    <!-- Chart.js for data visualization -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

    <style>
        body {
            background-color: #0F172A;
            color: #E2E8F0;
            font-family: 'Inter', sans-serif;
        }

        :root {
            --primary-color: #2563eb;
            --primary-light: #3b82f6;
            --secondary-color: #94a3b8;
            --accent-color: #10b981;
            --danger-color: #ef4444;
            --card-bg: #1e293b;
            --border-color: #334155;
        }

        .card-gradient {
            background: linear-gradient(135deg, #112240 0%, #1A3156 100%);
        }

        .table-header {
            background: linear-gradient(90deg, var(--primary-color), var(--primary-light));
            color: white;
        }

        .table-row:hover {
            background-color: rgba(11, 101, 198, 0.05);
        }

        .table-row {
            cursor: pointer;
            transition: all 0.2s ease;
        }

        .table-row:hover {
            background-color: rgba(11, 101, 198, 0.1);
        }

        /* Today highlighting for table rows */
        .today-row {
            border: 2px solid #64FFDA !important;
            background-color: rgba(100, 255, 218, 0.1) !important;
            box-shadow: 0 0 10px rgba(100, 255, 218, 0.3);
        }

        .badge-shift {
            padding: 0.25rem 0.75rem;
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: 500;
            color: white;
        }

        /* Specific shift type badge colors */
        .badge-rnr {
            background-color: #4caf50;
        }

        .badge-ds {
            background-color: #FFA726;
        }

        .badge-ns {
            background-color: #1E88E5;
        }

        .badge-al {
            background-color: #9C27B0;
        }

        .badge-sl {
            background-color: #F44336;
        }

        .badge-pl {
            background-color: #FF9800;
        }

        .badge-sd {
            background-color: #795548;
        }

        .badge-induction {
            background-color: #607D8B;
        }

        .badge-available {
            background-color: #8BC34A;
        }

        .badge-super {
            background-color: #3F51B5;
        }

        .badge-lwop {
            background-color: #9E9E9E;
        }

        .badge-office {
            background-color: #00BCD4;
        }

        .badge-default {
            background-color: #6b7280;
        }

        .stats-card {
            background: linear-gradient(135deg, #112240 0%, #1A3156 100%);
            border: 1px solid #334155;
        }

        /* Performance status indicators */
        .performance-excellent {
            background-color: rgba(43, 205, 114, 0.2);
            border-left: 4px solid #2BCD72;
        }

        .performance-good {
            background-color: rgba(255, 215, 109, 0.2);
            border-left: 4px solid #FFD76D;
        }

        .performance-poor {
            background-color: rgba(255, 215, 109, 0.2);
            border-left: 4px solid #FFD76D;
        }

        /*.performance-poor { background-color: rgba(255, 83, 112, 0.2); border-left: 4px solid #FF5370; }*/
        .performance-no-data {
            background-color: rgba(148, 163, 184, 0.2);
            border-left: 4px solid #94A3B8;
        }

        /* Capacity status indicators */
        .capacity-over {
            background-color: rgba(43, 205, 114, 0.1);
        }

        .capacity-under {
            background-color: rgba(255, 83, 112, 0.1);
        }

        .capacity-match {
            background-color: rgba(255, 215, 109, 0.1);
        }

        .capacity-no-target {
            background-color: rgba(148, 163, 184, 0.1);
        }

        /* Expandable row styles */
        .expandable-row {
            display: none;
            background-color: rgba(30, 41, 59, 0.5);
        }

        .expandable-row.show {
            display: table-row !important;
            animation: fadeIn 0.3s ease-in-out;
        }

        @keyframes fadeIn {
            from {
                opacity: 0;
            }

            to {
                opacity: 1;
            }
        }

        .expand-icon {
            transition: transform 0.2s ease;
        }

        .expand-icon.rotated {
            transform: rotate(90deg);
        }

        .driver-card {
            background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
            border: 1px solid #475569;
            border-radius: 8px;
            padding: 12px;
            margin: 8px 0;
        }

        /* Mobile card styles */
        .mobile-card {
            background: linear-gradient(135deg, #112240 0%, #1A3156 100%);
            border: 1px solid #334155;
            border-radius: 12px;
            padding: 16px;
            margin: 12px 0;
            cursor: pointer;
            transition: all 0.2s ease;
        }

        .mobile-card:hover {
            background: linear-gradient(135deg, #1A3156 0%, #243B6B 100%);
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(11, 101, 198, 0.2);
        }

        .mobile-card.today-card {
            border: 2px solid #64FFDA !important;
            background: linear-gradient(135deg, rgba(100, 255, 218, 0.1) 0%, rgba(100, 255, 218, 0.05) 100%) !important;
            box-shadow: 0 0 10px rgba(100, 255, 218, 0.3);
        }

        .mobile-expandable {
            display: none;
            margin-top: 12px;
            padding-top: 12px;
            border-top: 1px solid #475569;
        }

        .mobile-expandable.show {
            display: block;
            animation: fadeIn 0.3s ease-in-out;
        }

        .btn-secondary {
            background: linear-gradient(135deg, #475569 0%, #334155 100%);
            transition: all 0.2s ease;
        }

        .btn-secondary:hover {
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(71, 85, 105, 0.3);
        }

        /* Breathalyzer popup tooltip */
        .breatho-popup {
            position: fixed;
            background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
            border: 2px solid #64FFDA;
            border-radius: 8px;
            padding: 12px 16px;
            color: #e2e8f0;
            font-size: 14px;
            z-index: 10000;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5), 0 0 20px rgba(100, 255, 218, 0.3);
            pointer-events: none;
            max-width: 300px;
            animation: breathoPopupFadeIn 0.2s ease-out;
        }

        @keyframes breathoPopupFadeIn {
            from {
                opacity: 0;
                transform: scale(0.9);
            }
            to {
                opacity: 1;
                transform: scale(1);
            }
        }

        .breatho-popup::before {
            content: '';
            position: absolute;
            top: -8px;
            left: var(--arrow-offset, 50%);
            transform: translateX(-50%);
            width: 0;
            height: 0;
            border-left: 8px solid transparent;
            border-right: 8px solid transparent;
            border-bottom: 8px solid #64FFDA;
        }

        .breatho-popup-content {
            line-height: 1.6;
        }

        .breatho-circle-clickable {
            cursor: pointer;
            transition: transform 0.2s ease;
        }

        .breatho-circle-clickable:hover {
            transform: scale(1.2);
        }

        .loading-spinner {
            border: 2px solid #334155;
            border-top: 2px solid #0B65C6;
            border-radius: 50%;
            width: 20px;
            height: 20px;
            animation: spin 1s linear infinite;
        }

        @keyframes spin {
            0% {
                transform: rotate(0deg);
            }

            100% {
                transform: rotate(360deg);
            }
        }

        /* Toast notification styles */
        .toast-container {
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 9999;
            pointer-events: none;
        }

        .toast {
            background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
            border: 1px solid #475569;
            border-radius: 8px;
            padding: 12px 16px;
            margin-bottom: 8px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
            color: #E2E8F0;
            font-size: 0.875rem;
            font-weight: 500;
            min-width: 280px;
            max-width: 400px;
            opacity: 0;
            transform: translateX(100%);
            transition: all 0.3s ease;
            pointer-events: auto;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .toast.show {
            opacity: 1;
            transform: translateX(0);
        }

        .toast.success {
            border-left: 4px solid #2BCD72;
            background: linear-gradient(135deg, rgba(43, 205, 114, 0.1) 0%, rgba(43, 205, 114, 0.05) 100%);
        }

        .toast.error {
            border-left: 4px solid #FF5370;
            background: linear-gradient(135deg, rgba(255, 83, 112, 0.1) 0%, rgba(255, 83, 112, 0.05) 100%);
        }

        .toast.warning {
            border-left: 4px solid #FFD76D;
            background: linear-gradient(135deg, rgba(255, 215, 109, 0.1) 0%, rgba(255, 215, 109, 0.05) 100%);
        }

        .toast-icon {
            width: 16px;
            height: 16px;
            flex-shrink: 0;
        }

        .toast-close {
            margin-left: auto;
            background: none;
            border: none;
            color: #94A3B8;
            cursor: pointer;
            padding: 0;
            width: 16px;
            height: 16px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 2px;
            transition: color 0.2s ease;
        }

        .toast-close:hover {
            color: #E2E8F0;
        }

        @keyframes slideInRight {
            from {
                opacity: 0;
                transform: translateX(100%);
            }

            to {
                opacity: 1;
                transform: translateX(0);
            }
        }

        @keyframes slideOutRight {
            from {
                opacity: 1;
                transform: translateX(0);
            }

            to {
                opacity: 0;
                transform: translateX(100%);
            }
        }

        /* Tab Styles */
        .tab-button {
            border-color: transparent;
            color: #94A3B8;
        }

        .tab-button:hover {
            color: #E2E8F0;
            border-color: #374151;
        }

        .tab-button.active {
            color: #10B981;
            border-color: #10B981;
        }

        /* Tab link styling for navigation links */
        a.tab-button {
            text-decoration: none;
            display: inline-block;
        }

        .tab-content {
            animation: fadeIn 0.3s ease-in-out;
        }

        @keyframes fadeIn {
            from {
                opacity: 0;
                transform: translateY(10px);
            }

            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
    </style>
</head>

<body class="min-h-screen dashboard-road-scheduling">
    <!-- Toast Container -->
    <div class="toast-container" id="toast-container"></div>

    <!-- Header -->
    <header class="bg-card border-b border-gray-700">
        <div class="max-w-full mx-auto px-4 sm:px-6 lg:px-8">
            <div class="flex justify-between items-center h-16">
                <div class="flex items-center">
                    <img src="images/newhaul_n_logo.png" alt="Newhaul Logo" class="h-8 w-14 mr-2">
                    <h1 class="text-xl font-bold text-primary">Road Supervisors Scheduling Dashboard</h1>
                </div>
                <div class="text-sm text-secondary">
                    Last Updated: <?php echo date('d M Y H:i'); ?>
                </div>
            </div>
        </div>
    </header>

    <!-- Main Content -->
    <main class="max-w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">

        <!-- Tab Navigation -->
        <div class="mb-8">
            <div class="border-b border-gray-700">
                <nav class="-mb-px flex space-x-8" aria-label="Tabs">
                    <button id="mtdata-tab" class="tab-button active whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm focus:outline-none transition-colors duration-200" onclick="switchTab('mtdata')">
                        Roster vs MTData Matching Analysis
                    </button>
                    <button id="arrivals-tab" class="tab-button whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm focus:outline-none transition-colors duration-200" onclick="switchTab('arrivals')">
                        Port Arrivals Analysis
                    </button>
                    <a href="dashboard-road-scheduling-drivers/" class="tab-button whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm focus:outline-none transition-colors duration-200 hover:text-primary-400">
                        Individual Driver OTDR Performance
                    </a>
                </nav>
            </div>
        </div>

        <!-- MTData Matching Dashboard Tab Content -->
        <div id="mtdata-content" class="tab-content mb-12">
            <h2 class="text-2xl font-bold text-primary mb-6">Roster vs MTData Matching Analysis</h2>

            <!-- Daily MTData Matching Table -->
            <div class="bg-card rounded-xl shadow-lg card-gradient overflow-hidden mb-8">
                <div class="px-6 py-4 border-b border-gray-700">
                    <h3 class="text-xl font-semibold">Daily MTData Matching Analysis</h3>
                    <p class="text-secondary text-sm mt-1">
                        Roster schedules matched against MTData login/departure data (click rows to view driver details)
                    </p>
                </div>

                <!-- Load More Historical Button - Top -->
                <div class="px-6 py-4 border-b border-gray-700">
                    <button
                        id="load-more-historical-btn"
                        class="btn-secondary w-full text-white font-medium py-3 px-4 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 flex items-center justify-center"
                        data-offset="0">
                        <svg class="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
                        </svg>
                        Load Historical Data (3 days)
                    </button>
                </div>

                <!-- Desktop Table View (hidden on mobile) -->
                <div class="hidden md:block overflow-x-auto">
                    <table class="w-full min-w-max">
                        <thead class="table-header">
                            <tr>
                                <th class="px-4 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">Date</th>
                                <th class="px-4 py-3 text-center text-xs font-medium text-white uppercase tracking-wider">OTDR</th>
                                <th class="px-4 py-3 text-center text-xs font-medium text-white uppercase tracking-wider">0-5m</th>
                                <th class="px-4 py-3 text-center text-xs font-medium text-white uppercase tracking-wider">5-10m</th>
                                <th class="px-4 py-3 text-center text-xs font-medium text-white uppercase tracking-wider">10m+</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y divide-gray-700" id="desktop-performance-tbody">
                            <?php
                            // Get all dates in range for display (3 days ago to today)
                            $start_date = date('Y-m-d', strtotime('-3 days'));
                            $end_date = date('Y-m-d');
                            $current_date = $start_date;

                            while ($current_date <= $end_date):
                                $is_today = ($current_date === $today);
                                $is_past = ($current_date < $today);

                                $row_class = $is_today ? 'today-row' : ($is_past ? 'opacity-60' : '');

                                // Get kinesis data for this date
                                $day_data = isset($daily_kinesis_data[$current_date]) ? $daily_kinesis_data[$current_date] : [
                                    'driver_count' => 0,
                                    'drivers' => [],
                                    'all_drivers' => []
                                ];

                                // Format date
                                $formatted_date = date('d M Y', strtotime($current_date));
                                $day_of_week = date('l', strtotime($current_date));

                                // Calculate OTDR metrics for this date
                                $total_drivers = count($day_data['all_drivers']);
                                $valid_matches = 0;
                                $range_0_5min = 0;    // 0-5 minutes
                                $range_5_10min = 0;   // 5-10 minutes
                                $range_10plus = 0;    // 10+ minutes

                                foreach ($day_data['all_drivers'] as $driver) {
                                    $best_match = $driver['difference_best_match'] ?? '';

                                    if ($best_match && $best_match !== '-' && $best_match !== '' && $best_match !== 'could not match') {
                                        $valid_matches++;

                                        // Parse time difference
                                        $time_parts = explode(':', $best_match);
                                        $total_minutes = 0;

                                        if (count($time_parts) == 3) {
                                            $total_minutes = ($time_parts[0] * 60) + $time_parts[1] + ($time_parts[2] / 60);
                                        } elseif (count($time_parts) == 2) {
                                            $total_minutes = $time_parts[0] + ($time_parts[1] / 60);
                                        }

                                        // Categorize performance into distinct ranges
                                        if ($total_minutes <= 5) {
                                            $range_0_5min++;
                                        } elseif ($total_minutes <= 10) {
                                            $range_5_10min++;
                                        } else {
                                            $range_10plus++;
                                        }
                                    }
                                }

                                // Calculate percentages
                                $otdr_percentage = $valid_matches > 0 ? round((($range_0_5min + $range_5_10min) / $valid_matches) * 100) : 0;
                                $range_0_5min_percentage = $valid_matches > 0 ? round(($range_0_5min / $valid_matches) * 100) : 0;
                                $range_5_10min_percentage = $valid_matches > 0 ? round(($range_5_10min / $valid_matches) * 100) : 0;
                                $range_10plus_percentage = $valid_matches > 0 ? round(($range_10plus / $valid_matches) * 100) : 0;

                                // Determine row class based on OTDR performance
                                $match_class = 'performance-no-data';
                                if ($valid_matches > 0) {
                                    if ($otdr_percentage >= 80) {
                                        $match_class = 'performance-excellent';
                                    } elseif ($otdr_percentage >= 60) {
                                        $match_class = 'performance-good';
                                    } else {
                                        $match_class = 'performance-poor';
                                    }
                                }

                                // Determine OTDR badge color
                                $otdr_badge_class = 'bg-gray-600'; // default
                                if ($valid_matches > 0) {
                                    if ($otdr_percentage >= 90) {
                                        $otdr_badge_class = 'bg-green-600'; // Green for >= 90%
                                    } elseif ($otdr_percentage >= 80) {
                                        $otdr_badge_class = 'bg-yellow-600'; // Yellow for 80-89%
                                    } else {
                                        $otdr_badge_class = 'bg-red-600'; // Red for < 80%
                                    }
                                }

                                $date_id = str_replace('-', '_', $current_date);
                            ?>
                                <tr class="table-row <?php echo $row_class . ' ' . $match_class; ?>" data-date-id="<?php echo $date_id; ?>" style="cursor: pointer;">
                                    <td class="px-4 py-4 whitespace-nowrap">
                                        <div class="flex items-center">
                                            <svg class="w-4 h-4 mr-2 expand-icon text-secondary" id="icon-<?php echo $date_id; ?>" fill="none" stroke="currentColor" viewBox="0 0 24 24" style="transform: <?php echo $is_today ? 'rotate(90deg)' : 'rotate(0deg)'; ?>">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
                                            </svg>
                                            <div class="text-sm font-medium"><?php echo $formatted_date; ?></div>
                                            <div class="ml-2 text-xs text-secondary"><?php echo $day_of_week; ?></div>
                                            <?php if ($is_today): ?>
                                                <span class="ml-2 bg-accent-500 text-white text-xs px-2 py-1 rounded-full font-medium">
                                                    Today
                                                </span>
                                            <?php endif; ?>
                                        </div>
                                    </td>
                                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center font-medium">
                                        <span class="<?php echo $otdr_badge_class; ?> text-white px-2 py-1 rounded text-xs font-medium"><?php echo $otdr_percentage; ?>%</span>
                                    </td>
                                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center">
                                        <span class="bg-green-600 text-white px-2 py-1 rounded text-xs font-medium">
                                            <?php echo $range_0_5min_percentage; ?>%
                                        </span>
                                    </td>
                                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center">
                                        <span class="bg-yellow-600 text-white px-2 py-1 rounded text-xs font-medium">
                                            <?php echo $range_5_10min_percentage; ?>%
                                        </span>
                                    </td>
                                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center">
                                        <span class="bg-red-600 text-white px-2 py-1 rounded text-xs font-medium">
                                            <?php echo $range_10plus_percentage; ?>%
                                        </span>
                                    </td>
                                </tr>

                                <!-- Expandable row for driver kinesis details -->
                                <tr id="drivers-<?php echo $date_id; ?>" class="expandable-row <?php echo $is_today ? 'show' : ''; ?>">
                                    <td colspan="8" class="px-4 py-4">
                                        <div class="bg-slate-800 bg-opacity-50 rounded-lg p-4">
                                            <h4 class="text-sm font-semibold mb-3 text-accent-400">MTData Matching Details for <?php echo $formatted_date; ?></h4>
                                            <?php if (!empty($day_data['all_drivers'])):
                                                // Calculate breakdowns for All, DS, and NS
                                                list($otdr_breakdown_all, $valid_matches_all) = calculateOTDRBreakdown($day_data['all_drivers']);
                                                list($otdr_breakdown_ds, $valid_matches_ds) = calculateOTDRBreakdown($day_data['all_drivers'], 'DS');
                                                list($otdr_breakdown_ns, $valid_matches_ns) = calculateOTDRBreakdown($day_data['all_drivers'], 'NS');
                                            ?>
                                                <!-- OTDR Summary Tables -->
                                                <div class="flex gap-4 flex-wrap">
                                                    <?php
                                                    renderOTDRTable('All Shifts OTDR %', $otdr_breakdown_all, $valid_matches_all, $formatted_date, $otdr_badge_class);
                                                    renderOTDRTable('DS Shift OTDR %', $otdr_breakdown_ds, $valid_matches_ds, $formatted_date, $otdr_badge_class);
                                                    renderOTDRTable('NS Shift OTDR %', $otdr_breakdown_ns, $valid_matches_ns, $formatted_date, $otdr_badge_class);
                                                    ?>
                                                </div>

                                                <!-- Individual Driver Results Table -->
                                                <div class="mt-6">
                                                    <h5 class="text-sm font-semibold mb-3 text-accent-400">Individual Driver Results</h5>
                                                    <div class="overflow-x-auto">
                                                        <table class="w-full min-w-max text-sm">
                                                            <thead>
                                                                <tr class="bg-gray-700 text-xs font-medium text-gray-300 uppercase tracking-wider">
                                                                    <th class="px-3 py-2 text-left border-r border-gray-600">Driver Name</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Rostered Date</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Shift</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Destination</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Time</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Prime Mover</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Difference Best Match</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Breatho</th>
                                                                    <th class="px-3 py-2 text-center">Comments</th>
                                                                </tr>
                                                            </thead>
                                                            <tbody>
                                                                <?php foreach ($day_data['all_drivers'] as $index => $driver):
                                                                    $shift = strtoupper(trim($driver['shift'] ?? ''));
                                                                    $shift_class = 'badge-default';

                                                                    switch ($shift) {
                                                                        case 'RNR':
                                                                            $shift_class = 'badge-rnr';
                                                                            break;
                                                                        case 'DS':
                                                                            $shift_class = 'badge-ds';
                                                                            break;
                                                                        case 'NS':
                                                                            $shift_class = 'badge-ns';
                                                                            break;
                                                                        case 'AL':
                                                                            $shift_class = 'badge-al';
                                                                            break;
                                                                        case 'SL':
                                                                            $shift_class = 'badge-sl';
                                                                            break;
                                                                        case 'PL':
                                                                            $shift_class = 'badge-pl';
                                                                            break;
                                                                        case 'SD':
                                                                            $shift_class = 'badge-sd';
                                                                            break;
                                                                        case 'INDUCTION':
                                                                            $shift_class = 'badge-induction';
                                                                            break;
                                                                        case 'AVAILABLE':
                                                                            $shift_class = 'badge-available';
                                                                            break;
                                                                        case 'SUPER':
                                                                            $shift_class = 'badge-super';
                                                                            break;
                                                                        case 'LWOP':
                                                                            $shift_class = 'badge-lwop';
                                                                            break;
                                                                        case 'OFFICE':
                                                                            $shift_class = 'badge-office';
                                                                            break;
                                                                    }

                                                                    // Format time as AM/PM (without seconds)
                                                                    $formatted_time = $driver['time'] ? date('g:i A', strtotime($driver['time'])) : 'N/A';

                                                                    // Format rostered date
                                                                    $formatted_rostered_date = date('d/m/Y', strtotime($driver['rostered_date']));

                                                                    // Determine performance color based on best match difference
                                                                    $best_match = $driver['difference_best_match'] ?? '';
                                                                    $performance_class = 'bg-gray-600'; // default for no data/could not match

                                                                    // Check if this is today and the roster time is in the future
                                                                    $display_match = $best_match;
                                                                    if ($is_today && $driver['time'] && $best_match === 'could not match') {
                                                                        $current_time = date('H:i:s');
                                                                        $roster_time = $driver['time'];

                                                                        // If roster time is in the future, show "-" instead of "could not match"
                                                                        if ($roster_time > $current_time) {
                                                                            $display_match = '-';
                                                                        }
                                                                    }

                                                                    // Format time difference to HH:MM (remove seconds) and add +/- prefix
                                                                    if ($display_match && $display_match !== '-' && $display_match !== '' && $display_match !== 'could not match') {
                                                                        $time_parts = explode(':', $display_match);
                                                                        if (count($time_parts) >= 2) {
                                                                            $formatted_time_diff = $time_parts[0] . ':' . $time_parts[1];

                                                                            // Add +/- prefix based on best_match_timing
                                                                            $best_match_timing = $driver['best_match_timing'] ?? '';
                                                                            if ($best_match_timing === 'late') {
                                                                                $display_match = '+' . $formatted_time_diff;
                                                                            } elseif ($best_match_timing === 'early') {
                                                                                $display_match = '-' . $formatted_time_diff;
                                                                            } else {
                                                                                $display_match = $formatted_time_diff;
                                                                            }
                                                                        }
                                                                    }

                                                                    // Format Prime Mover for future times on today
                                                                    $display_vehicle = $driver['VehicleName'] ?? '-';
                                                                    if ($is_today && $driver['time'] && $display_vehicle !== '-') {
                                                                        $current_time = date('H:i:s');
                                                                        $roster_time = $driver['time'];

                                                                        // If roster time is in the future, show "-" instead of vehicle name
                                                                        if ($roster_time > $current_time) {
                                                                            $display_vehicle = '-';
                                                                        }
                                                                    }

                                                                    if ($best_match && $best_match !== '-' && $best_match !== '' && $best_match !== 'could not match') {
                                                                        // Parse time difference (format: HH:MM:SS or MM:SS)
                                                                        $time_parts = explode(':', $best_match);
                                                                        $total_minutes = 0;

                                                                        if (count($time_parts) == 3) {
                                                                            $total_minutes = ($time_parts[0] * 60) + $time_parts[1] + ($time_parts[2] / 60);
                                                                        } elseif (count($time_parts) == 2) {
                                                                            $total_minutes = $time_parts[0] + ($time_parts[1] / 60);
                                                                        }

                                                                        if ($total_minutes <= 5) {
                                                                            $performance_class = 'bg-green-600'; // 0-5 mins = Green
                                                                        } elseif ($total_minutes <= 10) {
                                                                            $performance_class = 'bg-yellow-600'; // 5-10 mins = Yellow
                                                                        } else {
                                                                            $performance_class = 'bg-red-600'; // 10+ mins = Red
                                                                        }
                                                                    }
                                                                ?>
                                                                    <tr class="border-b border-gray-600 hover:bg-gray-700">
                                                                        <td class="px-3 py-2 font-medium text-white border-r border-gray-600"><?php echo htmlspecialchars($driver['driver_name']); ?></td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600"><?php echo $formatted_rostered_date; ?></td>
                                                                        <td class="px-3 py-2 text-center border-r border-gray-600">
                                                                            <span class="badge-shift <?php echo $shift_class; ?> text-xs px-2 py-1 rounded"><?php echo htmlspecialchars($driver['shift']); ?></span>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600"><?php echo htmlspecialchars($driver['destination'] ?? '-'); ?></td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600"><?php echo $formatted_time; ?></td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600"><?php echo htmlspecialchars($display_vehicle); ?></td>
                                                                        <td class="px-3 py-2 text-center border-r border-gray-600">
                                                                            <span class="<?php echo $performance_class; ?> text-white px-2 py-1 rounded text-xs font-medium">
                                                                                <?php echo htmlspecialchars($display_match ?? '-'); ?>
                                                                            </span>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center border-r border-gray-600">
                                                                            <?php
                                                                            // Get breathalyzer tests (already fetched in groupKinesisDataByDate)
                                                                            $breatho_tests = $driver['breatho_tests'] ?? [];
                                                                            $breatho_tooltip = $driver['breatho_result'] ?? 'No result';
                                                                            $mtdata_pin = $driver['mtdata_pin'] ?? '';
                                                                            
                                                                            // DEBUG: Log what we have
                                                                            static $render_debug_count = 0;
                                                                            $render_debug_count++;
                                                                            if ($render_debug_count <= 3) {
                                                                                error_log("RENDER DEBUG #$render_debug_count: Driver " . ($driver['driver_name'] ?? 'unknown') . " has " . count($breatho_tests) . " breatho tests");
                                                                                if (!empty($breatho_tests)) {
                                                                                    error_log("RENDER DEBUG #$render_debug_count: First test status: " . ($breatho_tests[0]['status'] ?? 'no status'));
                                                                                }
                                                                            }
                                                                            
                                                                            if (empty($breatho_tests)) {
                                                                                // No results - show grey circle with PIN in tooltip
                                                                                $grey_tooltip = 'No result';
                                                                                if (!empty($mtdata_pin)) {
                                                                                    $grey_tooltip .= ' (looking for ID: ' . htmlspecialchars($mtdata_pin) . ')';
                                                                                } else {
                                                                                    $grey_tooltip .= ' (MTData PIN missing)';
                                                                                }
                                                                                echo '<div class="flex items-center justify-center gap-1" title="' . $grey_tooltip . '">';
                                                                                echo '<svg class="breatho-circle-clickable" width="25" height="25" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" onclick="showBreathoPopup(event, \'' . htmlspecialchars($grey_tooltip, ENT_QUOTES) . '\')">';
                                                                                echo '<circle cx="10" cy="10" r="8" fill="#94A3B8" stroke="#1e293b" stroke-width="2"/>';
                                                                                echo '</svg>';
                                                                                echo '</div>';
                                                                            } else {
                                                                                // Show multiple circles for multiple tests
                                                                                echo '<div class="flex items-center justify-center gap-1" title="' . htmlspecialchars($breatho_tooltip) . '">';
                                                                                foreach ($breatho_tests as $test) {
                                                                                    $color = '';
                                                                                    switch ($test['status']) {
                                                                                        case 'green':
                                                                                            $color = '#2BCD72';
                                                                                            break;
                                                                                        case 'red':
                                                                                            $color = '#FF5370';
                                                                                            break;
                                                                                        default:
                                                                                            $color = '#94A3B8';
                                                                                    }
                                                                                    echo '<svg class="breatho-circle-clickable" width="25" height="25" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" onclick="showBreathoPopup(event, \'' . htmlspecialchars($breatho_tooltip, ENT_QUOTES) . '\')">';
                                                                                    echo '<circle cx="10" cy="10" r="8" fill="' . $color . '" stroke="#1e293b" stroke-width="2"/>';
                                                                                    echo '</svg>';
                                                                                }
                                                                                echo '</div>';
                                                                            }
                                                                            ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center">
                                                                            <input type="text"
                                                                                class="comment-input bg-transparent border border-gray-600 rounded px-2 py-1 text-xs text-white w-full max-w-xs focus:border-accent-500 focus:bg-gray-800 focus:outline-none"
                                                                                data-driver="<?php echo htmlspecialchars($driver['driver_name']); ?>"
                                                                                data-date="<?php echo htmlspecialchars($driver['rostered_date']); ?>"
                                                                                value="<?php echo htmlspecialchars($driver['mtdata_matching_comments'] ?? ''); ?>"
                                                                                placeholder="Add comment..."
                                                                                maxlength="500">
                                                                        </td>
                                                                    </tr>
                                                                <?php endforeach; ?>
                                                            </tbody>
                                                        </table>
                                                    </div>
                                                </div>
                                            <?php else: ?>
                                                <p class="text-sm text-secondary">No MTData matching data available for this date.</p>
                                            <?php endif; ?>
                                        </div>
                                    </td>
                                </tr>
                            <?php
                                $current_date = date('Y-m-d', strtotime($current_date . ' +1 day'));
                            endwhile;
                            ?>
                        </tbody>
                    </table>
                </div>

                <!-- Load More Future Button - Bottom -->
                <div class="px-6 py-4 border-t border-gray-700">&nbsp;</div>

                <!-- Mobile Card View (visible only on mobile) -->
                <div class="md:hidden px-4 py-4" id="mobile-performance-container">
                    <?php
                    // Reset date range for mobile cards (3 days ago to today)
                    $start_date = date('Y-m-d', strtotime('-3 days'));
                    $end_date = date('Y-m-d');
                    $current_date = $start_date;

                    while ($current_date <= $end_date):
                        $is_today = ($current_date === $today);
                        $is_past = ($current_date < $today);

                        // Get kinesis data for this date
                        $day_data = isset($daily_kinesis_data[$current_date]) ? $daily_kinesis_data[$current_date] : [
                            'driver_count' => 0,
                            'drivers' => [],
                            'all_drivers' => []
                        ];

                        // Format date
                        $formatted_date = date('d M Y', strtotime($current_date));
                        $day_of_week = date('l', strtotime($current_date));

                        // Calculate OTDR metrics for mobile (same as desktop)
                        $total_drivers = count($day_data['all_drivers']);
                        $valid_matches = 0;
                        $range_0_5min = 0;    // 0-5 minutes
                        $range_5_10min = 0;   // 5-10 minutes
                        $range_10plus = 0;    // 10+ minutes
                        $best_matches = [];

                        foreach ($day_data['all_drivers'] as $driver) {
                            $best_match = $driver['difference_best_match'] ?? '';

                            if ($best_match && $best_match !== '-' && $best_match !== '' && $best_match !== 'could not match') {
                                $valid_matches++;
                                $best_matches[] = $best_match;

                                // Parse time difference
                                $time_parts = explode(':', $best_match);
                                $total_minutes = 0;

                                if (count($time_parts) == 3) {
                                    $total_minutes = ($time_parts[0] * 60) + $time_parts[1] + ($time_parts[2] / 60);
                                } elseif (count($time_parts) == 2) {
                                    $total_minutes = $time_parts[0] + ($time_parts[1] / 60);
                                }

                                // Categorize performance into distinct ranges
                                if ($total_minutes <= 5) {
                                    $range_0_5min++;
                                } elseif ($total_minutes <= 10) {
                                    $range_5_10min++;
                                } else {
                                    $range_10plus++;
                                }
                            }
                        }

                        // Calculate percentages
                        $otdr_percentage = $valid_matches > 0 ? round((($range_0_5min + $range_5_10min) / $valid_matches) * 100) : 0;
                        $range_0_5min_percentage = $valid_matches > 0 ? round(($range_0_5min / $valid_matches) * 100) : 0;
                        $range_5_10min_percentage = $valid_matches > 0 ? round(($range_5_10min / $valid_matches) * 100) : 0;
                        $range_10plus_percentage = $valid_matches > 0 ? round(($range_10plus / $valid_matches) * 100) : 0;

                        // Calculate average best match
                        $avg_best_match = count($best_matches) > 0 ? calculateAverageTimeDiff($best_matches) : '-';

                        // Determine OTDR badge color (same as desktop)
                        $otdr_badge_class = 'bg-gray-600'; // default
                        if ($valid_matches > 0) {
                            if ($otdr_percentage >= 90) {
                                $otdr_badge_class = 'bg-green-600'; // Green for >= 90%
                            } elseif ($otdr_percentage >= 80) {
                                $otdr_badge_class = 'bg-yellow-600'; // Yellow for 80-89%
                            } else {
                                $otdr_badge_class = 'bg-red-600'; // Red for < 80%
                            }
                        }

                        $card_class = $is_today ? 'today-card' : ($is_past ? 'opacity-60' : '');
                        $date_id_mobile = str_replace('-', '_', $current_date) . '_mobile';
                    ?>
                        <div class="mobile-card <?php echo $card_class; ?>" onclick="toggleMobileDrivers('<?php echo $date_id_mobile; ?>')">
                            <!-- Card Header -->
                            <div class="flex items-center justify-between mb-3">
                                <div class="flex items-center">
                                    <svg class="w-4 h-4 mr-2 expand-icon text-secondary" id="icon-<?php echo $date_id_mobile; ?>" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
                                    </svg>
                                    <div>
                                        <h4 class="text-lg font-semibold"><?php echo $formatted_date; ?> <span class="text-sm text-secondary font-normal"><?php echo $day_of_week; ?></span></h4>
                                    </div>
                                </div>
                                <div class="text-right">
                                    <?php if ($is_today): ?>
                                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-accent-500 text-gray-900">
                                            Today
                                        </span>
                                    <?php endif; ?>
                                </div>
                            </div>

                            <!-- Separator -->
                            <div class="border-t border-gray-600 border-opacity-30 mb-4"></div>

                            <!-- Card Content Grid -->
                            <div class="space-y-4">
                                <!-- OTDR Metrics Section (same as desktop) -->
                                <div>
                                    <div class="grid grid-cols-2 gap-4 text-sm">
                                        <div>
                                            <span class="text-secondary">Drivers:</span>
                                            <span class="ml-2 font-medium"><?php echo $total_drivers; ?></span>
                                        </div>
                                        <div>
                                            <span class="text-secondary">OTDR:</span>
                                            <span class="ml-2">
                                                <span class="<?php echo $otdr_badge_class; ?> text-white px-2 py-1 rounded text-xs font-medium"><?php echo $otdr_percentage; ?>%</span>
                                            </span>
                                        </div>
                                        <div>
                                            <span class="text-secondary">0-5m:</span>
                                            <span class="ml-2">
                                                <span class="bg-green-600 text-white px-2 py-1 rounded text-xs font-medium"><?php echo $range_0_5min_percentage; ?>%</span>
                                            </span>
                                        </div>
                                        <div>
                                            <span class="text-secondary">5-10m:</span>
                                            <span class="ml-2">
                                                <span class="bg-yellow-600 text-white px-2 py-1 rounded text-xs font-medium"><?php echo $range_5_10min_percentage; ?>%</span>
                                            </span>
                                        </div>
                                        <div>
                                            <span class="text-secondary">10m+:</span>
                                            <span class="ml-2">
                                                <span class="bg-red-600 text-white px-2 py-1 rounded text-xs font-medium"><?php echo $range_10plus_percentage; ?>%</span>
                                            </span>
                                        </div>
                                        <div>
                                            <span class="text-secondary">Avg Best Match:</span>
                                            <span class="ml-2 font-medium"><?php echo $avg_best_match; ?></span>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <!-- Expandable drivers section for mobile -->
                            <div id="mobile-drivers-<?php echo $date_id_mobile; ?>" class="mobile-expandable">
                                <h5 class="text-sm font-semibold mb-2 text-accent-400">MTData Matching Details</h5>
                                <?php if (!empty($day_data['all_drivers'])): ?>
                                    <div class="space-y-2">
                                        <?php foreach ($day_data['all_drivers'] as $index => $driver):
                                            $shift = strtoupper(trim($driver['shift'] ?? ''));
                                            $shift_class = 'badge-default';

                                            switch ($shift) {
                                                case 'RNR':
                                                    $shift_class = 'badge-rnr';
                                                    break;
                                                case 'DS':
                                                    $shift_class = 'badge-ds';
                                                    break;
                                                case 'NS':
                                                    $shift_class = 'badge-ns';
                                                    break;
                                                case 'AL':
                                                    $shift_class = 'badge-al';
                                                    break;
                                                case 'SL':
                                                    $shift_class = 'badge-sl';
                                                    break;
                                                case 'PL':
                                                    $shift_class = 'badge-pl';
                                                    break;
                                                case 'SD':
                                                    $shift_class = 'badge-sd';
                                                    break;
                                                case 'INDUCTION':
                                                    $shift_class = 'badge-induction';
                                                    break;
                                                case 'AVAILABLE':
                                                    $shift_class = 'badge-available';
                                                    break;
                                                case 'SUPER':
                                                    $shift_class = 'badge-super';
                                                    break;
                                                case 'LWOP':
                                                    $shift_class = 'badge-lwop';
                                                    break;
                                                case 'OFFICE':
                                                    $shift_class = 'badge-office';
                                                    break;
                                            }

                                            $formatted_time = $driver['time'] ? date('H:i', strtotime($driver['time'])) : 'N/A';
                                            $formatted_login_match = $driver['nearest_match_login'] ? date('H:i', strtotime($driver['nearest_match_login'])) : '-';
                                            $formatted_yard_match = $driver['nearest_match_leaving_yard'] ? date('H:i', strtotime($driver['nearest_match_leaving_yard'])) : '-';

                                            // Format best match for mobile view
                                            $mobile_best_match = $driver['difference_best_match'] ?? '-';

                                            // Check if this is today and the roster time is in the future
                                            if ($is_today && $driver['time'] && $mobile_best_match === 'could not match') {
                                                $current_time = date('H:i:s');
                                                $roster_time = $driver['time'];

                                                // If roster time is in the future, show "-" instead of "could not match"
                                                if ($roster_time > $current_time) {
                                                    $mobile_best_match = '-';
                                                }
                                            }

                                            // Format time difference to HH:MM (remove seconds) and add +/- prefix
                                            $display_match = $mobile_best_match;
                                            if ($display_match && $display_match !== '-' && $display_match !== '' && $display_match !== 'could not match') {
                                                $time_parts = explode(':', $display_match);
                                                if (count($time_parts) >= 2) {
                                                    $formatted_time_diff = $time_parts[0] . ':' . $time_parts[1];

                                                    // Add +/- prefix based on best_match_timing
                                                    $best_match_timing = $driver['best_match_timing'] ?? '';
                                                    if ($best_match_timing === 'late') {
                                                        $display_match = '+' . $formatted_time_diff;
                                                    } elseif ($best_match_timing === 'early') {
                                                        $display_match = '-' . $formatted_time_diff;
                                                    } else {
                                                        $display_match = $formatted_time_diff;
                                                    }
                                                }
                                            }

                                            // Format Prime Mover for future times on today (mobile view)
                                            $mobile_display_vehicle = $driver['VehicleName'] ?? '-';
                                            if ($is_today && $driver['time'] && $mobile_display_vehicle !== '-') {
                                                $current_time = date('H:i:s');
                                                $roster_time = $driver['time'];

                                                // If roster time is in the future, show "-" instead of vehicle name
                                                if ($roster_time > $current_time) {
                                                    $mobile_display_vehicle = '-';
                                                }
                                            }
                                        ?>
                                            <div class="bg-slate-700 bg-opacity-50 rounded p-3">
                                                <div class="flex items-center justify-between mb-2">
                                                    <div class="flex items-center space-x-3">
                                                        <span class="text-secondary text-xs w-6"><?php echo $index + 1; ?>.</span>
                                                        <span class="font-medium text-sm"><?php echo htmlspecialchars($driver['driver_name']); ?></span>
                                                    </div>
                                                    <div class="flex items-center space-x-2">
                                                        <span class="badge-shift <?php echo $shift_class; ?> text-xs"><?php echo htmlspecialchars($driver['shift']); ?></span>
                                                        <span class="text-secondary text-xs"><?php echo $formatted_time; ?></span>
                                                    </div>
                                                </div>
                                                <div class="grid grid-cols-2 gap-2 text-xs text-secondary">
                                                    <div><strong>Destination:</strong> <?php echo htmlspecialchars($driver['destination'] ?? '-'); ?></div>
                                                    <div><strong>Vehicle:</strong> <?php echo htmlspecialchars($mobile_display_vehicle); ?></div>
                                                    <div><strong>Login Match:</strong> <?php echo $formatted_login_match; ?></div>
                                                    <div><strong>Login Diff:</strong> <?php echo htmlspecialchars($driver['difference_login'] ?? '-'); ?></div>
                                                    <div><strong>Yard Match:</strong> <?php echo $formatted_yard_match; ?></div>
                                                    <div><strong>Yard Diff:</strong> <?php echo htmlspecialchars($driver['difference_leaving_yard'] ?? '-'); ?></div>
                                                    <div class="col-span-2"><strong>Best Match:</strong> <?php echo htmlspecialchars($display_match); ?></div>
                                                    <div class="col-span-2">
                                                        <strong>Breatho:</strong>
                                                        <?php
                                                        $mobile_breatho_tests = $driver['breatho_tests'] ?? [];
                                                        $mobile_breatho_tooltip = $driver['breatho_result'] ?? 'No result';
                                                        $mobile_mtdata_pin = $driver['mtdata_pin'] ?? '';
                                                        
                                                        if (empty($mobile_breatho_tests)) {
                                                            $mobile_grey_tooltip = 'No result';
                                                            if (!empty($mobile_mtdata_pin)) {
                                                                $mobile_grey_tooltip .= ' (looking for ID: ' . htmlspecialchars($mobile_mtdata_pin) . ')';
                                                            } else {
                                                                $mobile_grey_tooltip .= ' (MTData PIN missing)';
                                                            }
                                                            echo '<div class="flex items-center gap-1 mt-1" title="' . $mobile_grey_tooltip . '">';
                                                            echo '<svg class="breatho-circle-clickable" width="25" height="25" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" onclick="showBreathoPopup(event, \'' . htmlspecialchars($mobile_grey_tooltip, ENT_QUOTES) . '\')">';
                                                            echo '<circle cx="10" cy="10" r="8" fill="#94A3B8" stroke="#1e293b" stroke-width="2"/>';
                                                            echo '</svg>';
                                                            echo '</div>';
                                                        } else {
                                                            echo '<div class="flex items-center gap-1 mt-1" title="' . htmlspecialchars($mobile_breatho_tooltip) . '">';
                                                            foreach ($mobile_breatho_tests as $test) {
                                                                $color = '';
                                                                switch ($test['status']) {
                                                                    case 'green':
                                                                        $color = '#2BCD72';
                                                                        break;
                                                                    case 'red':
                                                                        $color = '#FF5370';
                                                                        break;
                                                                    default:
                                                                        $color = '#94A3B8';
                                                                }
                                                                echo '<svg class="breatho-circle-clickable" width="25" height="25" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" onclick="showBreathoPopup(event, \'' . htmlspecialchars($mobile_breatho_tooltip, ENT_QUOTES) . '\')">';
                                                                echo '<circle cx="10" cy="10" r="8" fill="' . $color . '" stroke="#1e293b" stroke-width="2"/>';
                                                                echo '</svg>';
                                                            }
                                                            echo '</div>';
                                                        }
                                                        ?>
                                                    </div>
                                                    <div class="col-span-2">
                                                        <strong>Comments:</strong>
                                                        <input type="text"
                                                            class="comment-input bg-transparent border border-gray-600 rounded px-2 py-1 text-xs text-white w-full mt-1 focus:border-accent-500 focus:bg-gray-800 focus:outline-none"
                                                            data-driver="<?php echo htmlspecialchars($driver['driver_name']); ?>"
                                                            data-date="<?php echo htmlspecialchars($driver['rostered_date']); ?>"
                                                            value="<?php echo htmlspecialchars($driver['mtdata_matching_comments'] ?? ''); ?>"
                                                            placeholder="Add comment..."
                                                            maxlength="500">
                                                    </div>
                                                </div>
                                            </div>
                                        <?php endforeach; ?>
                                    </div>
                                <?php else: ?>
                                    <p class="text-sm text-secondary">No MTData matching data available for this date.</p>
                                <?php endif; ?>
                            </div>
                        </div>
                    <?php
                        $current_date = date('Y-m-d', strtotime($current_date . ' +1 day'));
                    endwhile;
                    ?>
                </div>
            </div>
        </div>

        <!-- Port Arrivals Analysis Tab Content -->
        <div id="arrivals-content" class="tab-content" style="display: none;">
            <h2 class="text-2xl font-bold text-primary mb-6">Port Arrivals Analysis</h2>

            <!-- Daily Port Arrivals Table -->
            <div class="bg-card rounded-xl shadow-lg card-gradient overflow-hidden mb-8">
                <div class="px-6 py-4 border-b border-gray-700">
                    <h3 class="text-xl font-semibold">Daily Port Arrivals Performance</h3>
                    <p class="text-secondary text-sm mt-1">
                        Truck arrivals at port facilities with payload and timing analysis (click rows to view truck details)
                    </p>
                </div>

                <!-- Load More Historical Button - Top -->
                <div class="px-6 py-4 border-b border-gray-700">
                    <button
                        id="load-more-historical-arrivals-btn"
                        class="btn-secondary w-full text-white font-medium py-3 px-4 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 flex items-center justify-center"
                        data-offset="3">
                        <svg class="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
                        </svg>
                        Load Historical Arrivals (3 days)
                    </button>
                </div>

                <!-- Desktop Table View (hidden on mobile) -->
                <div class="hidden md:block overflow-x-auto">
                    <table class="w-full min-w-max">
                        <thead class="table-header">
                            <tr>
                                <th class="px-4 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">Date</th>
                                <th class="px-4 py-3 text-center text-xs font-medium text-white uppercase tracking-wider">Total Arrivals</th>
                                <th class="px-4 py-3 text-center text-xs font-medium text-white uppercase tracking-wider">Avg Wait Time</th>
                                <th class="px-4 py-3 text-center text-xs font-medium text-white uppercase tracking-wider">Flow Score</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y divide-gray-700" id="desktop-arrivals-tbody">
                            <?php
                            // Get all dates in range for display (3 days ago to today)
                            $start_date = date('Y-m-d', strtotime('-3 days'));
                            $end_date = date('Y-m-d');
                            $current_date = $start_date;

                            while ($current_date <= $end_date):
                                // Get unloader data for this date
                                $day_data = isset($daily_unloader_data[$current_date]) ? $daily_unloader_data[$current_date] : [
                                    'transaction_count' => 0,
                                    'transactions' => [],
                                    'all_transactions' => [],
                                    'shed5_transactions' => []
                                ];

                                // Extract shed5 data for this date
                                $shed5_data = [
                                    'all_transactions' => isset($day_data['shed5_transactions']) ? $day_data['shed5_transactions'] : []
                                ];

                                // Calculate metrics from actual data
                                $total_arrivals = count($day_data['all_transactions']);
                                $avg_wait_time = calculateAverageWaitTime($day_data['all_transactions']);
                                $flow_metrics = calculateFlowScore($day_data['all_transactions']);
                                $flow_score = $flow_metrics['flow_score'];

                                $date = $current_date;
                                $is_today = ($date === $today);
                                $is_past = ($date < $today);

                                $row_class = $is_today ? 'today-row' : ($is_past ? 'opacity-60' : '');

                                // Format date
                                $formatted_date = date('d M Y', strtotime($date));
                                $day_of_week = date('l', strtotime($date));

                                // Determine performance class based on flow score
                                $performance_class = 'performance-no-data';
                                if ($flow_score !== 'N/A') {
                                    if ($flow_score >= 80) {
                                        $performance_class = 'performance-excellent';
                                    } elseif ($flow_score >= 60) {
                                        $performance_class = 'performance-good';
                                    } else {
                                        $performance_class = 'performance-poor';
                                    }
                                }

                                $date_id = str_replace('-', '_', $date) . '_arrivals';
                            ?>
                                <tr class="table-row <?php echo $row_class . ' ' . $performance_class; ?>" data-date-id="<?php echo $date_id; ?>" style="cursor: pointer;">
                                    <td class="px-4 py-4 whitespace-nowrap">
                                        <div class="flex items-center">
                                            <svg class="w-4 h-4 mr-2 expand-icon text-secondary" id="icon-<?php echo $date_id; ?>" fill="none" stroke="currentColor" viewBox="0 0 24 24" style="transform: <?php echo $is_today ? 'rotate(90deg)' : 'rotate(0deg)'; ?>">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
                                            </svg>
                                            <div class="text-sm font-medium"><?php echo $formatted_date; ?></div>
                                            <div class="ml-2 text-xs text-secondary"><?php echo $day_of_week; ?></div>
                                            <?php if ($is_today): ?>
                                                <span class="ml-2 bg-accent-500 text-white text-xs px-2 py-1 rounded-full font-medium">
                                                    Today
                                                </span>
                                            <?php endif; ?>
                                        </div>
                                    </td>
                                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center font-medium">
                                        <span class="bg-blue-600 text-white px-2 py-1 rounded text-xs font-medium"><?php echo $total_arrivals; ?></span>
                                    </td>
                                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center">
                                        <span class="text-white"><?php echo $avg_wait_time; ?></span>
                                    </td>
                                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center">
                                        <?php if ($flow_score !== 'N/A'): ?>
                                            <?php
                                            // Determine flow score badge color
                                            $flow_badge_class = 'bg-gray-600';
                                            if ($flow_score >= 80) {
                                                $flow_badge_class = 'bg-green-600';
                                            } elseif ($flow_score >= 60) {
                                                $flow_badge_class = 'bg-yellow-600';
                                            } else {
                                                $flow_badge_class = 'bg-red-600';
                                            }
                                            ?>
                                            <span class="<?php echo $flow_badge_class; ?> text-white px-2 py-1 rounded text-xs font-medium">
                                                <?php echo $flow_score; ?>%
                                            </span>
                                        <?php else: ?>
                                            <span class="bg-gray-600 text-white px-2 py-1 rounded text-xs font-medium">N/A</span>
                                        <?php endif; ?>
                                    </td>
                                </tr>

                                <!-- Expandable row for truck arrival details -->
                                <tr id="arrivals-<?php echo $date_id; ?>" class="expandable-row <?php echo $is_today ? 'show' : ''; ?>">
                                    <td colspan="4" class="px-4 py-4">
                                        <div class="bg-slate-800 bg-opacity-50 rounded-lg p-4">
                                            <h4 class="text-sm font-semibold mb-3 text-accent-400">Port Arrival Details for <?php echo $formatted_date; ?></h4>
                                            <h5 class="text-sm font-semibold mb-3 text-accent-400">Unloader Transactions</h5>
                                            <!-- Summary Statistics -->
                                            <?php
                                            // Calculate metrics for this day
                                            $avg_wait_time = calculateAverageWaitTime($day_data['all_transactions']);
                                            $flow_metrics = calculateFlowScore($day_data['all_transactions']);
                                            ?>
                                            <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                                                <!-- Total Arrivals Card -->
                                                <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                                    <div class="flex items-center justify-between">
                                                        <div>
                                                            <p class="text-sm text-secondary">Total Arrivals</p>
                                                            <p class="text-2xl font-bold text-white"><?php echo $total_arrivals; ?></p>
                                                        </div>
                                                        <div class="p-2 bg-blue-600 bg-opacity-20 rounded-lg">
                                                            <svg class="w-6 h-6 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7v8a2 2 0 002 2h6M8 7V5a2 2 0 012-2h4.586a1 1 0 01.707.293l4.414 4.414a1 1 0 01.293.707V15a2 2 0 01-2 2v0a2 2 0 01-2-2v-2a2 2 0 00-2-2H8z" />
                                                            </svg>
                                                        </div>
                                                    </div>
                                                </div>

                                                <!-- Avg Wait Time Card -->
                                                <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                                    <div class="flex items-center justify-between">
                                                        <div>
                                                            <p class="text-sm text-secondary">Avg Wait Time</p>
                                                            <p class="text-2xl font-bold text-white"><?php echo $avg_wait_time; ?></p>
                                                        </div>
                                                        <div class="p-2 bg-yellow-600 bg-opacity-20 rounded-lg">
                                                            <svg class="w-6 h-6 text-yellow-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                                                            </svg>
                                                        </div>
                                                    </div>
                                                </div>

                                                <!-- Avg Unload Time Card -->
                                                <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                                    <div class="flex items-center justify-between">
                                                        <div>
                                                            <p class="text-sm text-secondary">Avg Unload Time</p>
                                                            <p class="text-2xl font-bold text-white"><?php echo calculateAverageUnloadTime($day_data['all_transactions']); ?></p>
                                                        </div>
                                                        <div class="p-2 bg-green-600 bg-opacity-20 rounded-lg">
                                                            <svg class="w-6 h-6 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                                                            </svg>
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>

                                            <!-- Additional Flow Metrics -->
                                            <?php if ($flow_metrics['flow_score'] !== 'N/A'): ?>
                                                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
                                                    <!-- Switch Rate Card -->
                                                    <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                                        <div class="flex items-center justify-between">
                                                            <div>
                                                                <p class="text-sm text-secondary">Switch Rate - Lower = better efficiency</p>
                                                                <p class="text-2xl font-bold text-white"><?php echo $flow_metrics['switch_rate']; ?>%</p>
                                                                <p class="text-xs text-gray-300 mt-1">Product/mine site changes between trucks.</p>
                                                            </div>
                                                            <div class="p-2 bg-red-600 bg-opacity-20 rounded-lg">
                                                                <svg class="w-6 h-6 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
                                                                </svg>
                                                            </div>
                                                        </div>
                                                    </div>

                                                    <!-- Longest Streak Card -->
                                                    <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                                        <div class="flex items-center justify-between">
                                                            <div>
                                                                <p class="text-sm text-secondary">Longest Streak - Higher = better</p>
                                                                <p class="text-2xl font-bold text-white"><?php echo $flow_metrics['longest_streak']; ?></p>
                                                                <p class="text-xs text-gray-300 mt-1">Max consecutive trucks with same product & mine site. </p>
                                                            </div>
                                                            <div class="p-2 bg-purple-600 bg-opacity-20 rounded-lg">
                                                                <svg class="w-6 h-6 text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                                                                </svg>
                                                            </div>
                                                        </div>
                                                    </div>

                                                    <!-- Gap Variation Card -->
                                                    <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                                        <div class="flex items-center justify-between">
                                                            <div>
                                                                <p class="text-sm text-secondary">Gap Variation - Lower = more consistent</p>
                                                                <p class="text-2xl font-bold text-white"><?php echo $flow_metrics['gap_cv']; ?>%</p>
                                                                <p class="text-xs text-gray-300 mt-1">Timing consistency between trucks.</p>
                                                            </div>
                                                            <div class="p-2 bg-indigo-600 bg-opacity-20 rounded-lg">
                                                                <svg class="w-6 h-6 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                                                                </svg>
                                                            </div>
                                                        </div>
                                                    </div>

                                                    <!-- Flow Score Card -->
                                                    <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                                        <div class="flex items-center justify-between">
                                                            <div>
                                                                <p class="text-sm text-secondary">Flow Score - Overall efficiency</p>
                                                                <p class="text-2xl font-bold text-white">
                                                                    <?php if ($flow_metrics['flow_score'] !== 'N/A'): ?>
                                                                        <?php echo $flow_metrics['flow_score']; ?>%
                                                                    <?php else: ?>
                                                                        N/A
                                                                    <?php endif; ?>
                                                                </p>
                                                                <p class="text-xs text-gray-300 mt-1">Timing (40%) + Switches (30%) + Streaks (30%).</p>
                                                            </div>
                                                            <div class="p-2 bg-cyan-600 bg-opacity-20 rounded-lg">
                                                                <svg class="w-6 h-6 text-cyan-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4M7.835 4.697a3.42 3.42 0 001.946-.806 3.42 3.42 0 014.438 0 3.42 3.42 0 001.946.806 3.42 3.42 0 013.138 3.138 3.42 3.42 0 00.806 1.946 3.42 3.42 0 010 4.438 3.42 3.42 0 00-.806 1.946 3.42 3.42 0 01-3.138 3.138 3.42 3.42 0 00-1.946.806 3.42 3.42 0 01-4.438 0 3.42 3.42 0 00-1.946-.806 3.42 3.42 0 01-3.138-3.138 3.42 3.42 0 00-.806-1.946 3.42 3.42 0 010-4.438 3.42 3.42 0 00.806-1.946 3.42 3.42 0 013.138-3.138z" />
                                                                </svg>
                                                            </div>
                                                        </div>
                                                    </div>
                                                </div>
                                            <?php endif; ?>

                                            <!-- Port Arrivals by Time Chart - Unloader (Shed 4 & 13) -->
                                            <div class="mt-6">
                                                <hr class="border-gray-600 mb-4">
                                                <h5 class="text-sm font-semibold mb-3 text-accent-400">Unloader Arrivals by Time - <?php echo $formatted_date; ?></h5>
                                                <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                                    <div class="chart-container" style="position: relative; height: 300px;">
                                                        <canvas id="unloaderChart-<?php echo $date_id; ?>"></canvas>
                                                    </div>
                                                </div>
                                            </div>

                                            <!-- Individual Unloader Transactions Table -->
                                            <div class="mt-6">

                                                <?php if (!empty($day_data['all_transactions'])): ?>
                                                    <div class="overflow-x-auto">
                                                        <table class="w-full min-w-max text-sm">
                                                            <thead>
                                                                <tr class="bg-gray-700 text-xs font-medium text-gray-300 uppercase tracking-wider">
                                                                    <th class="px-3 py-2 text-left border-r border-gray-600">ID</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Shed</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Truck</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Mine Site</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Product</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Loaded</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Slip Lane</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Unloader In</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Unloader Out</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Gap</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Wait Time</th>
                                                                    <th class="px-3 py-2 text-center">Unload Time</th>
                                                                </tr>
                                                            </thead>
                                                            <tbody>
                                                                <?php
                                                                // Sort transactions by slip lane time for gap calculation
                                                                $sorted_transactions = $day_data['all_transactions'];
                                                                usort($sorted_transactions, function ($a, $b) {
                                                                    $time_a = $a['trans_date_time_slip_lane'] ?? $a['trans_date_time_in'] ?? '';
                                                                    $time_b = $b['trans_date_time_slip_lane'] ?? $b['trans_date_time_in'] ?? '';
                                                                    return strtotime($time_a) <=> strtotime($time_b);
                                                                });

                                                                foreach ($sorted_transactions as $index => $transaction):
                                                                    // Get color for this mine site and product combination
                                                                    $row_color = getTruckRowColor($transaction['mine_site_name'], $transaction['trans_product']);
                                                                ?>
                                                                    <tr class="border-b border-gray-600 hover:bg-gray-700" style="background-color: <?php echo $row_color; ?>20; border-left: 4px solid <?php echo $row_color; ?>;">
                                                                        <td class="px-3 py-2 font-medium text-white border-r border-gray-600"><?php echo htmlspecialchars($transaction['trans_id']); ?></td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600"><?php echo htmlspecialchars($transaction['trans_shed']); ?></td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600"><?php echo htmlspecialchars($transaction['trans_truck']); ?></td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600" style="color: <?php echo $row_color; ?>; font-weight: 600;">
                                                                            <?php echo htmlspecialchars($transaction['mine_site_name']); ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600" style="color: <?php echo $row_color; ?>; font-weight: 600;">
                                                                            <?php echo htmlspecialchars($transaction['trans_product']); ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                                                            <?php echo $transaction['trans_ini_contact_date_time'] ? date('H:i', strtotime($transaction['trans_ini_contact_date_time'])) : '-'; ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                                                            <?php echo $transaction['trans_date_time_slip_lane'] ? date('H:i', strtotime($transaction['trans_date_time_slip_lane'])) : '-'; ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                                                            <?php echo $transaction['trans_date_time_in'] ? date('H:i', strtotime($transaction['trans_date_time_in'])) : '-'; ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                                                            <?php echo $transaction['trans_date_time_out'] ? date('H:i', strtotime($transaction['trans_date_time_out'])) : '-'; ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                                                            <?php
                                                                            // Calculate GAP between current and previous truck (like Gap CV calculation)
                                                                            $gap_time = '-';
                                                                            if ($index > 0) {
                                                                                // Get previous truck's time (prefer slip lane, fallback to unloader in)
                                                                                $prev_time = $sorted_transactions[$index - 1]['trans_date_time_slip_lane'] ?? $sorted_transactions[$index - 1]['trans_date_time_in'] ?? null;
                                                                                // Get current truck's time (prefer slip lane, fallback to unloader in)
                                                                                $curr_time = $transaction['trans_date_time_slip_lane'] ?? $transaction['trans_date_time_in'] ?? null;

                                                                                if ($prev_time && $curr_time) {
                                                                                    $gap_seconds = strtotime($curr_time) - strtotime($prev_time);

                                                                                    if ($gap_seconds >= 0) {
                                                                                        // Round to nearest minute based on 30-second threshold
                                                                                        $total_minutes = round($gap_seconds / 60);
                                                                                        $hours = floor($total_minutes / 60);
                                                                                        $minutes = $total_minutes % 60;

                                                                                        // Format as HH:MM
                                                                                        $gap_time = sprintf('%02d:%02d', $hours, $minutes);
                                                                                    }
                                                                                }
                                                                            } else {
                                                                                // First truck has no previous truck
                                                                                $gap_time = '-';
                                                                            }
                                                                            echo htmlspecialchars($gap_time);
                                                                            ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                                                            <?php
                                                                            $wait_time = isset($transaction['wait_time']) ? $transaction['wait_time'] : '-';
                                                                            $wait_badge_class = getWaitTimeBadgeClass($wait_time);
                                                                            ?>
                                                                            <span class="<?php echo $wait_badge_class; ?>">
                                                                                <?php echo htmlspecialchars($wait_time); ?>
                                                                            </span>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300">
                                                                            <?php echo isset($transaction['unload_time']) ? htmlspecialchars($transaction['unload_time']) : '-'; ?>
                                                                        </td>
                                                                    </tr>
                                                                <?php endforeach; ?>
                                                            </tbody>
                                                        </table>
                                                    </div>
                                                <?php else: ?>
                                                    <p class="text-sm text-secondary">No unloader transaction data available for this date.</p>
                                                <?php endif; ?>
                                            </div>

                                            <!-- Shed5 Transactions Table -->
                                            <div class="mt-6">
                                                <hr>
                                                <h5 class="text-sm font-semibold mt-3 mb-3 text-accent-400">Shed 5 Transactions</h5>

                                                <?php if (!empty($shed5_data['all_transactions'])): ?>
                                                    <!-- Shed5 Summary Cards -->
                                                    <?php
                                                    // Calculate Shed5 metrics
                                                    $shed5_total_arrivals = count($shed5_data['all_transactions']);

                                                    // Calculate average unload time
                                                    $shed5_unload_times = [];
                                                    foreach ($shed5_data['all_transactions'] as $transaction) {
                                                        if (!empty($transaction['unload_time']) && $transaction['unload_time'] !== '-') {
                                                            $shed5_unload_times[] = $transaction['unload_time'];
                                                        }
                                                    }
                                                    $shed5_avg_unload_time = !empty($shed5_unload_times) ? calculateAverageTime($shed5_unload_times) : 'N/A';

                                                    // Calculate average gap time
                                                    $shed5_gap_times = [];
                                                    $sorted_shed5_for_gap = $shed5_data['all_transactions'];
                                                    usort($sorted_shed5_for_gap, function ($a, $b) {
                                                        $time_a = $a['trans_date_time_slip_lane'] ?? $a['trans_date_time_in'] ?? '';
                                                        $time_b = $b['trans_date_time_slip_lane'] ?? $b['trans_date_time_in'] ?? '';
                                                        return strtotime($time_a) <=> strtotime($time_b);
                                                    });

                                                    for ($i = 1; $i < count($sorted_shed5_for_gap); $i++) {
                                                        $prev_time = $sorted_shed5_for_gap[$i - 1]['trans_date_time_slip_lane'] ?? $sorted_shed5_for_gap[$i - 1]['trans_date_time_in'] ?? null;
                                                        $curr_time = $sorted_shed5_for_gap[$i]['trans_date_time_slip_lane'] ?? $sorted_shed5_for_gap[$i]['trans_date_time_in'] ?? null;

                                                        if ($prev_time && $curr_time) {
                                                            $gap_seconds = strtotime($curr_time) - strtotime($prev_time);
                                                            if ($gap_seconds >= 0) {
                                                                $total_minutes = round($gap_seconds / 60);
                                                                $hours = floor($total_minutes / 60);
                                                                $minutes = $total_minutes % 60;
                                                                $shed5_gap_times[] = sprintf('%02d:%02d', $hours, $minutes);
                                                            }
                                                        }
                                                    }
                                                    $shed5_avg_gap_time = !empty($shed5_gap_times) ? calculateAverageTime($shed5_gap_times) : 'N/A';
                                                    ?>

                                                    <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                                                        <!-- Total Arrivals Card -->
                                                        <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                                            <div class="flex items-center justify-between">
                                                                <div>
                                                                    <p class="text-sm text-secondary">Total Arrivals</p>
                                                                    <p class="text-2xl font-bold text-white"><?php echo $shed5_total_arrivals; ?></p>
                                                                </div>
                                                                <div class="p-2 bg-blue-600 bg-opacity-20 rounded-lg">
                                                                    <svg class="w-6 h-6 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7v8a2 2 0 002 2h6M8 7V5a2 2 0 012-2h4.586a1 1 0 01.707.293l4.414 4.414a1 1 0 01.293.707V15a2 2 0 01-2 2v0a2 2 0 01-2-2v-2a2 2 0 00-2-2H8z" />
                                                                    </svg>
                                                                </div>
                                                            </div>
                                                        </div>

                                                        <!-- Avg Unload Time Card -->
                                                        <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                                            <div class="flex items-center justify-between">
                                                                <div>
                                                                    <p class="text-sm text-secondary">Avg Unload Time</p>
                                                                    <p class="text-2xl font-bold text-white"><?php echo $shed5_avg_unload_time; ?></p>
                                                                </div>
                                                                <div class="p-2 bg-green-600 bg-opacity-20 rounded-lg">
                                                                    <svg class="w-6 h-6 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                                                                    </svg>
                                                                </div>
                                                            </div>
                                                        </div>

                                                        <!-- Avg Gap Card -->
                                                        <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                                            <div class="flex items-center justify-between">
                                                                <div>
                                                                    <p class="text-sm text-secondary">Avg Gap</p>
                                                                    <p class="text-2xl font-bold text-white"><?php echo $shed5_avg_gap_time; ?></p>
                                                                </div>
                                                                <div class="p-2 bg-orange-600 bg-opacity-20 rounded-lg">
                                                                    <svg class="w-6 h-6 text-orange-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
                                                                    </svg>
                                                                </div>
                                                            </div>
                                                        </div>
                                                    </div>

                                                    <!-- Port Arrivals by Time Chart - Shed 5 -->
                                                    <div class="mt-6">
                                                        <hr class="border-gray-600 mb-4">
                                                        <h5 class="text-sm font-semibold mb-3 text-accent-400">Shed 5 Arrivals by Time - <?php echo $formatted_date; ?></h5>
                                                        <div class="bg-slate-700 bg-opacity-50 rounded-lg p- mb-6 border border-gray-600">
                                                            <div class="chart-container" style="position: relative; height: 300px;">
                                                                <canvas id="shed5Chart-<?php echo $date_id; ?>"></canvas>
                                                            </div>
                                                        </div>
                                                    </div>

                                                    <div class="overflow-x-auto">
                                                        <table class="w-full min-w-max text-sm">
                                                            <thead>
                                                                <tr class="bg-gray-700 text-xs font-medium text-gray-300 uppercase tracking-wider">
                                                                    <th class="px-3 py-2 text-left border-r border-gray-600">ID</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Shed</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Truck</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Mine Site</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Product</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Loaded</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Unloader In</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Unloader Out</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Gap</th>
                                                                    <th class="px-3 py-2 text-center border-r border-gray-600">Wait Time</th>
                                                                    <th class="px-3 py-2 text-center">Unload Time</th>
                                                                </tr>
                                                            </thead>
                                                            <tbody>
                                                                <?php
                                                                // Sort shed5 transactions by slip lane time for gap calculation
                                                                $sorted_shed5_transactions = $shed5_data['all_transactions'];
                                                                usort($sorted_shed5_transactions, function ($a, $b) {
                                                                    $time_a = $a['trans_date_time_slip_lane'] ?? $a['trans_date_time_in'] ?? '';
                                                                    $time_b = $b['trans_date_time_slip_lane'] ?? $b['trans_date_time_in'] ?? '';
                                                                    return strtotime($time_a) <=> strtotime($time_b);
                                                                });

                                                                foreach ($sorted_shed5_transactions as $index => $transaction):
                                                                    // Get color for this mine site and product combination
                                                                    $row_color = getTruckRowColor($transaction['mine_site_name'], $transaction['trans_product']);
                                                                ?>
                                                                    <tr class="border-b border-gray-600 hover:bg-gray-700" style="background-color: <?php echo $row_color; ?>20; border-left: 4px solid <?php echo $row_color; ?>;">
                                                                        <td class="px-3 py-2 font-medium text-white border-r border-gray-600"><?php echo htmlspecialchars($transaction['trans_id']); ?></td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600"><?php echo htmlspecialchars($transaction['trans_shed']); ?></td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600"><?php echo htmlspecialchars($transaction['trans_truck']); ?></td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600" style="color: <?php echo $row_color; ?>; font-weight: 600;">
                                                                            <?php echo htmlspecialchars($transaction['mine_site_name']); ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600" style="color: <?php echo $row_color; ?>; font-weight: 600;">
                                                                            <?php echo htmlspecialchars($transaction['trans_product']); ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                                                            <?php echo $transaction['trans_ini_contact_date_time'] ? date('H:i', strtotime($transaction['trans_ini_contact_date_time'])) : '-'; ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                                                            <?php echo $transaction['trans_date_time_in'] ? date('H:i', strtotime($transaction['trans_date_time_in'])) : '-'; ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                                                            <?php echo $transaction['trans_date_time_out'] ? date('H:i', strtotime($transaction['trans_date_time_out'])) : '-'; ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                                                            <?php
                                                                            // Calculate GAP between current and previous truck (same logic as unloader)
                                                                            $gap_time = '-';
                                                                            if ($index > 0) {
                                                                                // Get previous truck's time (prefer slip lane, fallback to unloader in)
                                                                                $prev_time = $sorted_shed5_transactions[$index - 1]['trans_date_time_slip_lane'] ?? $sorted_shed5_transactions[$index - 1]['trans_date_time_in'] ?? null;
                                                                                // Get current truck's time (prefer slip lane, fallback to unloader in)
                                                                                $curr_time = $transaction['trans_date_time_slip_lane'] ?? $transaction['trans_date_time_in'] ?? null;

                                                                                if ($prev_time && $curr_time) {
                                                                                    $gap_seconds = strtotime($curr_time) - strtotime($prev_time);

                                                                                    if ($gap_seconds >= 0) {
                                                                                        // Round to nearest minute based on 30-second threshold
                                                                                        $total_minutes = round($gap_seconds / 60);
                                                                                        $hours = floor($total_minutes / 60);
                                                                                        $minutes = $total_minutes % 60;

                                                                                        // Format as HH:MM
                                                                                        $gap_time = sprintf('%02d:%02d', $hours, $minutes);
                                                                                    }
                                                                                }
                                                                            } else {
                                                                                // First truck has no previous truck
                                                                                $gap_time = '-';
                                                                            }
                                                                            echo htmlspecialchars($gap_time);
                                                                            ?>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                                                            <?php
                                                                            $wait_time = isset($transaction['wait_time']) ? $transaction['wait_time'] : '-';
                                                                            $wait_badge_class = getWaitTimeBadgeClass($wait_time);
                                                                            ?>
                                                                            <span class="<?php echo $wait_badge_class; ?>">
                                                                                <?php echo htmlspecialchars($wait_time); ?>
                                                                            </span>
                                                                        </td>
                                                                        <td class="px-3 py-2 text-center text-gray-300">
                                                                            <?php echo isset($transaction['unload_time']) ? htmlspecialchars($transaction['unload_time']) : '-'; ?>
                                                                        </td>
                                                                    </tr>
                                                                <?php endforeach; ?>
                                                            </tbody>
                                                        </table>
                                                    </div>
                                                <?php else: ?>
                                                    <p class="text-sm text-secondary">No shed5 transaction data available for this date.</p>
                                                <?php endif; ?>
                                            </div>
                                        </div>
                                    </td>
                                </tr>
                            <?php
                                $current_date = date('Y-m-d', strtotime($current_date . ' +1 day'));
                            endwhile; ?>
                        </tbody>
                    </table>
                </div>

                <!-- Load More Future Button - Bottom -->
                <div class="px-6 py-4 border-t border-gray-700">&nbsp;</div>

                <!-- Mobile Card View (visible only on mobile) -->
                <div class="md:hidden px-4 py-4" id="mobile-arrivals-container">
                    <?php
                    // Reset date for mobile view
                    $current_date_mobile = $start_date;
                    while ($current_date_mobile <= $end_date):
                        // Get unloader data for this date
                        $day_data_mobile = isset($daily_unloader_data[$current_date_mobile]) ? $daily_unloader_data[$current_date_mobile] : [
                            'transaction_count' => 0,
                            'transactions' => [],
                            'all_transactions' => [],
                            'shed5_transactions' => []
                        ];

                        // Extract shed5 data for this date (mobile)
                        $shed5_data = [
                            'all_transactions' => isset($day_data_mobile['shed5_transactions']) ? $day_data_mobile['shed5_transactions'] : []
                        ];

                        $date = $current_date_mobile;
                        $is_today = ($date === $today);
                        $is_past = ($date < $today);

                        // Format date
                        $formatted_date = date('d M Y', strtotime($date));
                        $day_of_week = date('l', strtotime($date));

                        $card_class = $is_today ? 'today-card' : ($is_past ? 'opacity-60' : '');
                        $date_id_mobile = str_replace('-', '_', $date) . '_arrivals_mobile';

                        // Calculate metrics for mobile card (same as desktop)
                        $mobile_total_arrivals = count($day_data_mobile['all_transactions']);
                        $mobile_avg_wait_time = calculateAverageWaitTime($day_data_mobile['all_transactions']);
                        $mobile_flow_metrics = calculateFlowScore($day_data_mobile['all_transactions']);
                        $mobile_flow_score = $mobile_flow_metrics['flow_score'];
                    ?>
                        <div class="mobile-card <?php echo $card_class; ?>" onclick="toggleMobileArrivals('<?php echo $date_id_mobile; ?>')">
                            <!-- Card Header -->
                            <div class="flex items-center justify-between mb-3">
                                <div class="flex items-center">
                                    <svg class="w-4 h-4 mr-2 expand-icon text-secondary" id="icon-<?php echo $date_id_mobile; ?>" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
                                    </svg>
                                    <div>
                                        <h4 class="text-lg font-semibold"><?php echo $formatted_date; ?> <span class="text-sm text-secondary font-normal"><?php echo $day_of_week; ?></span></h4>
                                    </div>
                                </div>
                                <div class="text-right">
                                    <?php if ($is_today): ?>
                                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-accent-500 text-gray-900">
                                            Today
                                        </span>
                                    <?php endif; ?>
                                </div>
                            </div>

                            <!-- Separator -->
                            <div class="border-t border-gray-600 border-opacity-30 mb-4"></div>

                            <!-- Card Content Grid -->
                            <div class="space-y-4">
                                <div>
                                    <div class="grid grid-cols-3 gap-4 text-sm">
                                        <div class="text-center">
                                            <div class="text-lg font-bold text-white">
                                                <span class="bg-blue-600 text-white px-2 py-1 rounded text-xs font-medium"><?php echo $mobile_total_arrivals; ?></span>
                                            </div>
                                            <div class="text-xs text-secondary mt-1">Total Arrivals</div>
                                        </div>
                                        <div class="text-center">
                                            <div class="text-lg font-bold text-white"><?php echo $mobile_avg_wait_time; ?></div>
                                            <div class="text-xs text-secondary mt-1">Avg Wait Time</div>
                                        </div>
                                        <div class="text-center">
                                            <div class="text-lg font-bold text-white">
                                                <?php if ($mobile_flow_score !== 'N/A'): ?>
                                                    <?php
                                                    // Determine flow score badge color
                                                    $mobile_flow_badge_class = 'bg-gray-600';
                                                    if ($mobile_flow_score >= 80) {
                                                        $mobile_flow_badge_class = 'bg-green-600';
                                                    } elseif ($mobile_flow_score >= 60) {
                                                        $mobile_flow_badge_class = 'bg-yellow-600';
                                                    } else {
                                                        $mobile_flow_badge_class = 'bg-red-600';
                                                    }
                                                    ?>
                                                    <span class="<?php echo $mobile_flow_badge_class; ?> text-white px-2 py-1 rounded text-xs font-medium">
                                                        <?php echo $mobile_flow_score; ?>%
                                                    </span>
                                                <?php else: ?>
                                                    <span class="bg-gray-600 text-white px-2 py-1 rounded text-xs font-medium">N/A</span>
                                                <?php endif; ?>
                                            </div>
                                            <div class="text-xs text-secondary mt-1">Flow Score</div>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <!-- Expandable arrivals section for mobile -->
                            <div id="mobile-arrivals-<?php echo $date_id_mobile; ?>" class="mobile-expandable">
                                <h5 class="text-sm font-semibold mb-2 text-accent-400">Unloader Transaction Details</h5>
                                <?php if (!empty($day_data_mobile['all_transactions'])): ?>
                                    <div class="space-y-2">
                                        <?php
                                        // Sort transactions by slip lane time for gap calculation (same as desktop)
                                        $mobile_sorted_transactions = $day_data_mobile['all_transactions'];
                                        usort($mobile_sorted_transactions, function ($a, $b) {
                                            $time_a = $a['trans_date_time_slip_lane'] ?? $a['trans_date_time_in'] ?? '';
                                            $time_b = $b['trans_date_time_slip_lane'] ?? $b['trans_date_time_in'] ?? '';
                                            return strtotime($time_a) <=> strtotime($time_b);
                                        });

                                        foreach ($mobile_sorted_transactions as $index => $transaction):
                                            // Get color for this mine site and product combination
                                            $mobile_row_color = getTruckRowColor($transaction['mine_site_name'], $transaction['trans_product']);
                                        ?>
                                            <div class="bg-slate-700 bg-opacity-50 rounded p-3" style="background-color: <?php echo $mobile_row_color; ?>20; border-left: 4px solid <?php echo $mobile_row_color; ?>;">
                                                <div class="flex items-center justify-between mb-2">
                                                    <div class="flex items-center space-x-3">
                                                        <span class="text-secondary text-xs w-6"><?php echo $index + 1; ?>.</span>
                                                        <span class="font-medium text-sm">ID: <?php echo htmlspecialchars($transaction['trans_id']); ?></span>
                                                    </div>
                                                    <div class="flex items-center space-x-2">
                                                        <span class="bg-blue-600 text-white px-2 py-1 rounded text-xs font-medium"><?php echo htmlspecialchars($transaction['trans_shed']); ?></span>
                                                    </div>
                                                </div>
                                                <div class="grid grid-cols-2 gap-2 text-xs text-secondary">
                                                    <div><strong>Truck:</strong> <?php echo htmlspecialchars($transaction['trans_truck']); ?></div>
                                                    <div><strong>Product:</strong> <span style="color: <?php echo $mobile_row_color; ?>; font-weight: 600;"><?php echo htmlspecialchars($transaction['trans_product']); ?></span></div>
                                                    <div><strong>Mine Site:</strong> <span style="color: <?php echo $mobile_row_color; ?>; font-weight: 600;"><?php echo htmlspecialchars($transaction['mine_site_name']); ?></span></div>
                                                    <div><strong>Loaded:</strong> <?php echo $transaction['trans_ini_contact_date_time'] ? date('H:i', strtotime($transaction['trans_ini_contact_date_time'])) : '-'; ?></div>
                                                    <div><strong>Slip Lane:</strong> <?php echo $transaction['trans_date_time_slip_lane'] ? date('H:i', strtotime($transaction['trans_date_time_slip_lane'])) : '-'; ?></div>
                                                    <div><strong>Unloader In:</strong> <?php echo $transaction['trans_date_time_in'] ? date('H:i', strtotime($transaction['trans_date_time_in'])) : '-'; ?></div>
                                                    <div><strong>Unloader Out:</strong> <?php echo $transaction['trans_date_time_out'] ? date('H:i', strtotime($transaction['trans_date_time_out'])) : '-'; ?></div>
                                                    <div><strong>Gap:</strong>
                                                        <?php
                                                        // Calculate GAP between current and previous truck (like Gap CV calculation)
                                                        $mobile_gap_time = '-';
                                                        if ($index > 0) {
                                                            // Get previous truck's time (prefer slip lane, fallback to unloader in)
                                                            $mobile_prev_time = $mobile_sorted_transactions[$index - 1]['trans_date_time_slip_lane'] ?? $mobile_sorted_transactions[$index - 1]['trans_date_time_in'] ?? null;
                                                            // Get current truck's time (prefer slip lane, fallback to unloader in)
                                                            $mobile_curr_time = $transaction['trans_date_time_slip_lane'] ?? $transaction['trans_date_time_in'] ?? null;

                                                            if ($mobile_prev_time && $mobile_curr_time) {
                                                                $mobile_gap_seconds = strtotime($mobile_curr_time) - strtotime($mobile_prev_time);

                                                                if ($mobile_gap_seconds >= 0) {
                                                                    // Round to nearest minute based on 30-second threshold
                                                                    $mobile_total_minutes = round($mobile_gap_seconds / 60);
                                                                    $mobile_hours = floor($mobile_total_minutes / 60);
                                                                    $mobile_minutes = $mobile_total_minutes % 60;

                                                                    // Format as HH:MM
                                                                    $mobile_gap_time = sprintf('%02d:%02d', $mobile_hours, $mobile_minutes);
                                                                }
                                                            }
                                                        } else {
                                                            // First truck has no previous truck
                                                            $mobile_gap_time = '-';
                                                        }
                                                        echo htmlspecialchars($mobile_gap_time);
                                                        ?>
                                                    </div>
                                                    <div><strong>Wait Time:</strong>
                                                        <?php
                                                        $mobile_wait_time = isset($transaction['wait_time']) ? $transaction['wait_time'] : '-';
                                                        $mobile_wait_badge_class = getWaitTimeBadgeClass($mobile_wait_time);
                                                        ?>
                                                        <span class="<?php echo $mobile_wait_badge_class; ?>">
                                                            <?php echo htmlspecialchars($mobile_wait_time); ?>
                                                        </span>
                                                    </div>
                                                    <div><strong>Unload Time:</strong> <?php echo isset($transaction['unload_time']) ? htmlspecialchars($transaction['unload_time']) : '-'; ?></div>
                                                </div>
                                            </div>
                                        <?php endforeach; ?>
                                    </div>
                                <?php else: ?>
                                    <p class="text-sm text-secondary">No unloader transaction data available for this date.</p>
                                <?php endif; ?>

                                <!-- Shed5 Transaction Details for Mobile -->
                                <h5 class="text-sm font-semibold mb-2 mt-4 text-accent-400">Shed5 Transaction Details</h5>
                                <?php if (!empty($shed5_data['all_transactions'])): ?>
                                    <div class="space-y-2">
                                        <?php
                                        // Sort shed5 transactions by slip lane time for gap calculation (same as desktop)
                                        $mobile_sorted_shed5_transactions = $shed5_data['all_transactions'];
                                        usort($mobile_sorted_shed5_transactions, function ($a, $b) {
                                            $time_a = $a['trans_date_time_slip_lane'] ?? $a['trans_date_time_in'] ?? '';
                                            $time_b = $b['trans_date_time_slip_lane'] ?? $b['trans_date_time_in'] ?? '';
                                            return strtotime($time_a) <=> strtotime($time_b);
                                        });

                                        foreach ($mobile_sorted_shed5_transactions as $index => $transaction):
                                            // Get color for this mine site and product combination
                                            $mobile_shed5_row_color = getTruckRowColor($transaction['mine_site_name'], $transaction['trans_product']);
                                        ?>
                                            <div class="bg-slate-700 bg-opacity-50 rounded p-3" style="background-color: <?php echo $mobile_shed5_row_color; ?>20; border-left: 4px solid <?php echo $mobile_shed5_row_color; ?>;">
                                                <div class="flex items-center justify-between mb-2">
                                                    <div class="flex items-center space-x-3">
                                                        <span class="text-secondary text-xs w-6"><?php echo $index + 1; ?>.</span>
                                                        <span class="font-medium text-sm">ID: <?php echo htmlspecialchars($transaction['trans_id']); ?></span>
                                                    </div>
                                                    <div class="flex items-center space-x-2">
                                                        <span class="bg-blue-600 text-white px-2 py-1 rounded text-xs font-medium"><?php echo htmlspecialchars($transaction['trans_shed']); ?></span>
                                                    </div>
                                                </div>
                                                <div class="grid grid-cols-2 gap-2 text-xs text-secondary">
                                                    <div><strong>Truck:</strong> <?php echo htmlspecialchars($transaction['trans_truck']); ?></div>
                                                    <div><strong>Product:</strong> <span style="color: <?php echo $mobile_shed5_row_color; ?>; font-weight: 600;"><?php echo htmlspecialchars($transaction['trans_product']); ?></span></div>
                                                    <div><strong>Mine Site:</strong> <span style="color: <?php echo $mobile_shed5_row_color; ?>; font-weight: 600;"><?php echo htmlspecialchars($transaction['mine_site_name']); ?></span></div>
                                                    <div><strong>Loaded:</strong> <?php echo $transaction['trans_ini_contact_date_time'] ? date('H:i', strtotime($transaction['trans_ini_contact_date_time'])) : '-'; ?></div>
                                                    <div><strong>Unloader In:</strong> <?php echo $transaction['trans_date_time_in'] ? date('H:i', strtotime($transaction['trans_date_time_in'])) : '-'; ?></div>
                                                    <div><strong>Unloader Out:</strong> <?php echo $transaction['trans_date_time_out'] ? date('H:i', strtotime($transaction['trans_date_time_out'])) : '-'; ?></div>
                                                    <div><strong>Gap:</strong>
                                                        <?php
                                                        // Calculate GAP between current and previous truck (same logic as desktop)
                                                        $mobile_gap_time = '-';
                                                        if ($index > 0) {
                                                            // Get previous truck's time (prefer slip lane, fallback to unloader in)
                                                            $prev_time = $mobile_sorted_shed5_transactions[$index - 1]['trans_date_time_slip_lane'] ?? $mobile_sorted_shed5_transactions[$index - 1]['trans_date_time_in'] ?? null;
                                                            // Get current truck's time (prefer slip lane, fallback to unloader in)
                                                            $curr_time = $transaction['trans_date_time_slip_lane'] ?? $transaction['trans_date_time_in'] ?? null;

                                                            if ($prev_time && $curr_time) {
                                                                $gap_seconds = strtotime($curr_time) - strtotime($prev_time);

                                                                if ($gap_seconds >= 0) {
                                                                    // Round to nearest minute based on 30-second threshold
                                                                    $total_minutes = round($gap_seconds / 60);
                                                                    $hours = floor($total_minutes / 60);
                                                                    $minutes = $total_minutes % 60;

                                                                    // Format as HH:MM
                                                                    $mobile_gap_time = sprintf('%02d:%02d', $hours, $minutes);
                                                                }
                                                            }
                                                        }
                                                        echo htmlspecialchars($mobile_gap_time);
                                                        ?>
                                                    </div>
                                                    <div><strong>Wait Time:</strong>
                                                        <?php
                                                        $mobile_shed5_wait_time = isset($transaction['wait_time']) ? $transaction['wait_time'] : '-';
                                                        $mobile_shed5_wait_badge_class = getWaitTimeBadgeClass($mobile_shed5_wait_time);
                                                        ?>
                                                        <span class="<?php echo $mobile_shed5_wait_badge_class; ?>">
                                                            <?php echo htmlspecialchars($mobile_shed5_wait_time); ?>
                                                        </span>
                                                    </div>
                                                    <div><strong>Unload Time:</strong> <?php echo isset($transaction['unload_time']) ? htmlspecialchars($transaction['unload_time']) : '-'; ?></div>
                                                </div>
                                            </div>
                                        <?php endforeach; ?>
                                    </div>
                                <?php else: ?>
                                    <p class="text-sm text-secondary">No shed5 transaction data available for this date.</p>
                                <?php endif; ?>
                            </div>
                        </div>
                    <?php
                        $current_date_mobile = date('Y-m-d', strtotime($current_date_mobile . ' +1 day'));
                    endwhile; ?>
                </div>
            </div>
        </div>

    </main>

    <!-- JavaScript -->
    <script>
        // Tab switching function (global)
        window.switchTab = function(tabName) {
            // Hide all tab contents
            const tabContents = document.querySelectorAll('.tab-content');
            tabContents.forEach(content => {
                content.style.display = 'none';
            });

            // Remove active class from all tab buttons
            const tabButtons = document.querySelectorAll('.tab-button');
            tabButtons.forEach(button => {
                button.classList.remove('active');
            });

            // Show selected tab content
            const selectedContent = document.getElementById(tabName + '-content');
            if (selectedContent) {
                selectedContent.style.display = 'block';
            }

            // Add active class to selected tab button
            const selectedButton = document.getElementById(tabName + '-tab');
            if (selectedButton) {
                selectedButton.classList.add('active');
            }
        };

        // Calculate average time from array of time strings (global function for Shed5 cards)
        window.calculateJSAverageTime = function(times) {
            if (!times || times.length === 0) return 'N/A';

            let totalMinutes = 0;
            let validCount = 0;

            times.forEach(time => {
                if (!time || time === '-' || time === 'N/A') return;

                const parts = time.split(':');
                if (parts.length >= 2) {
                    const hours = parseInt(parts[0]) || 0;
                    const minutes = parseInt(parts[1]) || 0;
                    totalMinutes += (hours * 60) + minutes;
                    validCount++;
                }
            });

            if (validCount === 0) return 'N/A';

            const avgMinutes = Math.round(totalMinutes / validCount);
            const hours = Math.floor(avgMinutes / 60);
            const mins = avgMinutes % 60;

            return String(hours).padStart(2, '0') + ':' + String(mins).padStart(2, '0');
        };

        // Add event listeners to table rows
        document.addEventListener('DOMContentLoaded', function() {

            // Define toggle function inside DOMContentLoaded to ensure it's available
            function toggleDrivers(dateId) {
                // Handle both drivers and arrivals sections
                const driversRow = document.getElementById('drivers-' + dateId);
                const arrivalsRow = document.getElementById('arrivals-' + dateId);
                const icon = document.getElementById('icon-' + dateId);

                if (!icon) return;

                // Check if this is a drivers row or arrivals row
                if (driversRow) {
                    if (driversRow.classList.contains('show')) {
                        driversRow.classList.remove('show');
                        icon.style.transform = 'rotate(0deg)';
                    } else {
                        driversRow.classList.add('show');
                        icon.style.transform = 'rotate(90deg)';
                    }
                } else if (arrivalsRow) {
                    if (arrivalsRow.classList.contains('show')) {
                        arrivalsRow.classList.remove('show');
                        icon.style.transform = 'rotate(0deg)';
                    } else {
                        arrivalsRow.classList.add('show');
                        icon.style.transform = 'rotate(90deg)';
                        
                        // Load both port arrival charts when arrivals row is expanded
                        if (dateId.includes('arrivals')) {
                            // Extract the date from dateId (format: YYYY_MM_DD_arrivals)
                            const dateParts = dateId.replace('_arrivals', '').split('_');
                            if (dateParts.length === 3) {
                                const date = dateParts.join('-'); // Convert to YYYY-MM-DD format
                                // Load both charts with a small delay between them
                                setTimeout(() => {
                                    loadPortArrivalChart(dateId, date, 'unloader');
                                }, 100);
                                setTimeout(() => {
                                    loadPortArrivalChart(dateId, date, 'shed5');
                                }, 200);
                            }
                        }
                    }
                }
            }

            // Make it globally accessible
            window.toggleDrivers = toggleDrivers;

            const tableRows = document.querySelectorAll('tr[data-date-id]');

            tableRows.forEach(function(row) {
                const dateId = row.getAttribute('data-date-id');

                row.addEventListener('click', function(e) {
                    window.toggleDrivers(dateId);
                });
            });

            // Initialize comment input event listeners
            initializeCommentInputs();
            
            // Load charts for any rows that are expanded by default (today's row)
            const expandedRows = document.querySelectorAll('.expandable-row.show');
            expandedRows.forEach(function(row) {
                const rowId = row.id;
                if (rowId && rowId.includes('arrivals-') && rowId.includes('_arrivals')) {
                    // Extract dateId from row ID (format: arrivals-YYYY_MM_DD_arrivals)
                    const dateId = rowId.replace('arrivals-', '');
                    const dateParts = dateId.replace('_arrivals', '').split('_');
                    if (dateParts.length === 3) {
                        const date = dateParts.join('-'); // Convert to YYYY-MM-DD format
                        // Small delay to ensure DOM is ready, load both charts
                        setTimeout(() => {
                            loadPortArrivalChart(dateId, date, 'unloader');
                        }, 500);
                        setTimeout(() => {
                            loadPortArrivalChart(dateId, date, 'shed5');
                        }, 600);
                    }
                }
            });
        });

        // Comment saving functionality
        function initializeCommentInputs() {
            const commentInputs = document.querySelectorAll('.comment-input');
            commentInputs.forEach(input => {
                // Store original value for comparison
                input.dataset.originalValue = input.value;

                // Add blur event listener for auto-save
                input.addEventListener('blur', function() {
                    saveComment(this);
                });

                // Prevent row expansion when clicking on input
                input.addEventListener('click', function(e) {
                    e.stopPropagation();
                });
            });
        }

        function saveComment(inputElement) {
            const driverName = inputElement.dataset.driver;
            const rosteredDate = inputElement.dataset.date;
            const newComment = inputElement.value.trim();
            const originalValue = inputElement.dataset.originalValue || '';

            // Only save if value has changed
            if (newComment === originalValue) {
                return;
            }

            // Show saving state
            const originalBorder = inputElement.style.borderColor;
            inputElement.style.borderColor = '#FFD76D'; // Yellow border for saving
            inputElement.disabled = true;

            // Create loading indicator
            const loadingSpinner = document.createElement('div');
            loadingSpinner.className = 'inline-block w-3 h-3 border border-gray-400 border-t-accent-500 rounded-full animate-spin ml-2';
            loadingSpinner.id = 'loading-' + driverName.replace(/\s+/g, '') + '-' + rosteredDate;
            inputElement.parentNode.appendChild(loadingSpinner);

            // Make AJAX request
            fetch('save_mtdata_comment.php', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded',
                    },
                    body: `driver_name=${encodeURIComponent(driverName)}&rostered_date=${encodeURIComponent(rosteredDate)}&comment=${encodeURIComponent(newComment)}`
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        // Success - green border briefly and toast
                        inputElement.style.borderColor = '#2BCD72';
                        inputElement.dataset.originalValue = newComment;

                        // Show success toast
                        showSuccessToast(`Comment saved for ${driverName}`);

                        // Reset border after 2 seconds
                        setTimeout(() => {
                            inputElement.style.borderColor = originalBorder;
                        }, 2000);

                        console.log('Comment saved successfully for', driverName, rosteredDate);
                    } else {
                        // Error - red border and toast
                        inputElement.style.borderColor = '#FF5370';
                        console.error('Error saving comment:', data.message);

                        // Show error toast
                        showErrorToast(data.message || 'Failed to save comment');

                        // Reset border after 3 seconds
                        setTimeout(() => {
                            inputElement.style.borderColor = originalBorder;
                        }, 3000);
                    }
                })
                .catch(error => {
                    // Network error - red border and toast
                    inputElement.style.borderColor = '#FF5370';
                    console.error('Network error saving comment:', error);

                    // Show error toast
                    showErrorToast('Network error. Please try again.');

                    // Reset border after 3 seconds
                    setTimeout(() => {
                        inputElement.style.borderColor = originalBorder;
                    }, 3000);
                })
                .finally(() => {
                    // Remove loading spinner and re-enable input
                    const spinner = document.getElementById('loading-' + driverName.replace(/\s+/g, '') + '-' + rosteredDate);
                    if (spinner) {
                        spinner.remove();
                    }
                    inputElement.disabled = false;
                });
        }

        function showCommentError(inputElement, message) {
            // Create error tooltip
            const errorTooltip = document.createElement('div');
            errorTooltip.className = 'absolute z-10 bg-red-600 text-white text-xs px-2 py-1 rounded shadow-lg -mt-8 left-0';
            errorTooltip.textContent = message;
            errorTooltip.id = 'error-tooltip-' + Date.now();

            // Position relative to input
            inputElement.parentNode.style.position = 'relative';
            inputElement.parentNode.appendChild(errorTooltip);

            // Remove after 3 seconds
            setTimeout(() => {
                if (errorTooltip.parentNode) {
                    errorTooltip.parentNode.removeChild(errorTooltip);
                }
            }, 3000);
        }

        // Toast notification functions
        function showToast(message, type = 'success', duration = 3000) {
            const toastContainer = document.getElementById('toast-container');
            if (!toastContainer) return;

            // Create toast element
            const toast = document.createElement('div');
            toast.className = `toast ${type}`;

            // Create icon based on type
            let iconSvg = '';
            if (type === 'success') {
                iconSvg = `<svg class="toast-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
                </svg>`;
            } else if (type === 'error') {
                iconSvg = `<svg class="toast-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                </svg>`;
            } else if (type === 'warning') {
                iconSvg = `<svg class="toast-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z"/>
                </svg>`;
            }

            // Set toast content
            toast.innerHTML = `
                ${iconSvg}
                <span class="toast-message">${message}</span>
                <button class="toast-close" onclick="closeToast(this.parentElement)">
                    <svg fill="none" stroke="currentColor" viewBox="0 0 24 24" width="12" height="12">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                    </svg>
                </button>
            `;

            // Add to container
            toastContainer.appendChild(toast);

            // Trigger animation
            setTimeout(() => {
                toast.classList.add('show');
            }, 10);

            // Auto-remove after duration
            setTimeout(() => {
                closeToast(toast);
            }, duration);

            return toast;
        }

        function closeToast(toastElement) {
            if (!toastElement) return;

            toastElement.classList.remove('show');

            // Remove from DOM after animation
            setTimeout(() => {
                if (toastElement.parentNode) {
                    toastElement.parentNode.removeChild(toastElement);
                }
            }, 300);
        }

        // Helper functions for specific toast types
        function showSuccessToast(message, duration = 3000) {
            return showToast(message, 'success', duration);
        }

        function showErrorToast(message, duration = 4000) {
            return showToast(message, 'error', duration);
        }

        function showWarningToast(message, duration = 3500) {
            return showToast(message, 'warning', duration);
        }

        // Toggle driver details for mobile view
        function toggleMobileDrivers(dateId) {
            const driversSection = document.getElementById('mobile-drivers-' + dateId);
            const icon = document.getElementById('icon-' + dateId);

            if (driversSection.style.display === 'none' || driversSection.style.display === '') {
                driversSection.style.display = 'block';
                icon.style.transform = 'rotate(90deg)';
            } else {
                driversSection.style.display = 'none';
                icon.style.transform = 'rotate(0deg)';
            }
        }

        // Toggle arrivals details for mobile view
        function toggleMobileArrivals(dateId) {
            const arrivalsSection = document.getElementById('mobile-arrivals-' + dateId);
            const icon = document.getElementById('icon-' + dateId);

            if (arrivalsSection.style.display === 'none' || arrivalsSection.style.display === '') {
                arrivalsSection.style.display = 'block';
                icon.style.transform = 'rotate(90deg)';
            } else {
                arrivalsSection.style.display = 'none';
                icon.style.transform = 'rotate(0deg)';
            }
        }

        // Initialize expandable rows as hidden
        document.addEventListener('DOMContentLoaded', function() {
            const expandableRows = document.querySelectorAll('.expandable-row');
            expandableRows.forEach(row => {
                row.style.display = 'none';
            });

            const mobileExpandables = document.querySelectorAll('.mobile-expandable');
            mobileExpandables.forEach(section => {
                section.style.display = 'none';
            });
        });

        // Port Arrivals Chart Functions
        let arrivalCharts = {}; // Store chart instances by date

        /**
         * Creates a port arrival counts histogram chart for a specific canvas
         * @param {string} canvasId - The canvas element ID (e.g., "unloaderChart-2024_10_07_arrivals")
         * @param {Array} arrivalData - Array of arrival count data with time_of_day and count properties
         */
        function createPortArrivalChart(canvasId, arrivalData) {
            const canvas = document.getElementById(canvasId);
            
            if (!canvas) {
                console.warn('Canvas not found for canvasId:', canvasId);
                return;
            }
            
            const ctx = canvas.getContext('2d');
            
            // Destroy existing chart if it exists
            if (arrivalCharts[canvasId]) {
                arrivalCharts[canvasId].destroy();
            }
            
            // Prepare data for Chart.js
            const labels = arrivalData.map(item => item.time_of_day);
            const counts = arrivalData.map(item => parseInt(item.count));
            
            // Create conditional colors based on count values (same as port operations dashboard)
            const backgroundColors = counts.map(count => {
                if (count === 1) {
                    return 'rgba(20, 122, 243, 0.8)'; // Blue for 1
                } else if (count === 2) {
                    return 'rgba(43, 205, 114, 0.8)'; // Green for 2
                } else if (count === 3) {
                    return 'rgba(255, 152, 60, 0.8)'; // Orange for 3
                } else if (count >= 4) {
                    return 'rgba(255, 83, 112, 0.8)'; // Red for 4+
                } else {
                    return 'rgba(148, 163, 184, 0.3)'; // Gray for 0
                }
            });
            
            const borderColors = counts.map(count => {
                if (count === 1) {
                    return 'rgba(20, 122, 243, 1)'; // Blue border for 1
                } else if (count === 2) {
                    return 'rgba(43, 205, 114, 1)'; // Green border for 2
                } else if (count === 3) {
                    return 'rgba(255, 152, 60, 1)'; // Orange border for 3
                } else if (count >= 4) {
                    return 'rgba(255, 83, 112, 1)'; // Red border for 4+
                } else {
                    return 'rgba(148, 163, 184, 0.5)'; // Gray border for 0
                }
            });
            
            arrivalCharts[canvasId] = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Truck Arrivals',
                        data: counts,
                        backgroundColor: backgroundColors,
                        borderColor: borderColors,
                        borderWidth: 1,
                        borderRadius: 4,
                        borderSkipped: false
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: false
                        },
                        tooltip: {
                            backgroundColor: 'rgba(17, 34, 64, 0.95)',
                            titleColor: '#E2E8F0',
                            bodyColor: '#94A3B8',
                            borderColor: 'rgba(100, 255, 218, 0.3)',
                            borderWidth: 1,
                            callbacks: {
                                title: function(context) {
                                    return 'Time: ' + context[0].label;
                                },
                                label: function(context) {
                                    return 'Arrivals: ' + context.parsed.y;
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            grid: {
                                color: 'rgba(255, 255, 255, 0.1)',
                                drawBorder: false
                            },
                            ticks: {
                                color: '#94A3B8',
                                font: {
                                    size: 10
                                },
                                maxRotation: 45,
                                minRotation: 45
                            },
                            title: {
                                display: true,
                                text: 'Time of Day',
                                color: '#E2E8F0',
                                font: {
                                    size: 12,
                                    weight: 'bold'
                                }
                            }
                        },
                        y: {
                            beginAtZero: true,
                            grid: {
                                color: 'rgba(255, 255, 255, 0.1)',
                                drawBorder: false
                            }, 
                            ticks: {
                                color: '#94A3B8',
                                font: {
                                    size: 10
                                },
                                stepSize: 1
                            },
                            title: {
                                display: true,
                                text: 'Number of Arrivals',
                                color: '#E2E8F0',
                                font: {
                                    size: 12,
                                    weight: 'bold'
                                }
                            }
                        }
                    },
                    interaction: {
                        intersect: false,
                        mode: 'index'
                    },
                    animation: {
                        duration: 1000,
                        easing: 'easeInOutQuart'
                    }
                }
            });
        }

        /**
         * Fetches arrival counts data for a specific date and shed type, then creates the chart
         * @param {string} dateId - The date identifier
         * @param {string} date - The date in YYYY-MM-DD format
         * @param {string} shedType - The shed type ('unloader' for Shed 4&13, 'shed5' for Shed 5)
         */
        function loadPortArrivalChart(dateId, date, shedType = 'unloader') {
            const canvasId = shedType + 'Chart-' + dateId;
            const canvas = document.getElementById(canvasId);
            if (!canvas) return;
            
            const container = canvas.parentElement;
            container.innerHTML = '<div class="flex items-center justify-center h-full"><div class="text-secondary">Loading chart data...</div></div>';
            
            // Fetch data from the port operations endpoint with shed filter
            fetch('get_port_arrival_counts.php?date=' + encodeURIComponent(date) + '&shed=' + encodeURIComponent(shedType))
                .then(response => response.json())
                .then(data => {
                    // Restore canvas
                    container.innerHTML = '<canvas id="' + canvasId + '"></canvas>';
                    
                    if (data.success && data.data && data.data.length > 0) {
                        createPortArrivalChart(canvasId, data.data);
                    } else {
                        container.innerHTML = '<div class="flex items-center justify-center h-full"><div class="text-secondary">No arrival data available for this date</div></div>';
                    }
                })
                .catch(error => {
                    console.error('Error loading arrival chart data:', error);
                    container.innerHTML = '<div class="flex items-center justify-center h-full"><div class="text-red-400">Error loading chart data</div></div>';
                });
        }

        // AJAX pagination functions - moved inside DOMContentLoaded to avoid null element errors
    </script>



    </main>

    <!-- Footer -->
    <footer class="mt-12 bg-card border-t border-gray-700">
        <div class="max-w-full mx-auto px-4 sm:px-6 lg:px-8 py-4">
            <div class="text-center text-sm text-secondary">
                © <?php echo date('Y'); ?> Newhaul - Road - Driver Scheduling
            </div>
        </div>
    </footer>

    <script>
        function toggleDrivers(dateId) {
            const expandableRow = document.getElementById('drivers-' + dateId);
            const icon = document.getElementById('icon-' + dateId);

            if (expandableRow.classList.contains('show')) {
                expandableRow.classList.remove('show');
                icon.classList.remove('rotated');
            } else {
                // Hide all other expanded rows
                const allExpandableRows = document.querySelectorAll('.expandable-row');
                const allIcons = document.querySelectorAll('.expand-icon');

                allExpandableRows.forEach(row => row.classList.remove('show'));
                allIcons.forEach(ic => ic.classList.remove('rotated'));

                // Show the clicked row
                expandableRow.classList.add('show');
                icon.classList.add('rotated');
            }
        }

        function toggleMobileDrivers(dateId) {
            const expandableRow = document.getElementById('mobile-drivers-' + dateId);
            const icon = document.getElementById('icon-' + dateId);

            if (expandableRow.classList.contains('show')) {
                expandableRow.classList.remove('show');
                icon.classList.remove('rotated');
            } else {
                // Hide all other expanded rows
                const allExpandableRows = document.querySelectorAll('.mobile-expandable');
                const allIcons = document.querySelectorAll('.expand-icon');

                allExpandableRows.forEach(row => row.classList.remove('show'));
                allIcons.forEach(ic => ic.classList.remove('rotated'));

                // Show the clicked row
                expandableRow.classList.add('show');
                icon.classList.add('rotated');
            }
        }

        // Breathalyzer popup functionality
        let breathoPopup = null;

        function showBreathoPopup(event, tooltipText) {
            event.stopPropagation();
            
            // Remove existing popup if any
            if (breathoPopup) {
                breathoPopup.remove();
            }
            
            // Create new popup
            breathoPopup = document.createElement('div');
            breathoPopup.className = 'breatho-popup';
            breathoPopup.innerHTML = `<div class="breatho-popup-content">${tooltipText}</div>`;
            document.body.appendChild(breathoPopup);
            
            // Get the SVG element's position
            const svg = event.target.closest('svg');
            const svgRect = svg.getBoundingClientRect();
            
            // Calculate the center of the SVG (where the circle is)
            const circleCenterX = svgRect.left + (svgRect.width / 2);
            const circleCenterY = svgRect.top + (svgRect.height / 2);
            
            // Get popup dimensions
            const popupRect = breathoPopup.getBoundingClientRect();
            
            // Calculate position (below the circle, centered on the circle's center)
            let left = circleCenterX - (popupRect.width / 2);
            let top = svgRect.bottom + 10;
            
            // Adjust if popup goes off screen
            if (left + popupRect.width > window.innerWidth) {
                left = window.innerWidth - popupRect.width - 10;
            }
            if (left < 10) {
                left = 10;
            }
            if (top + popupRect.height > window.innerHeight) {
                top = svgRect.top - popupRect.height - 10;
            }
            
            breathoPopup.style.left = left + 'px';
            breathoPopup.style.top = top + 'px';
            
            // Position the arrow to point at the circle center
            const arrowOffset = circleCenterX - left;
            breathoPopup.style.setProperty('--arrow-offset', arrowOffset + 'px');
        }

        function hideBreathoPopup() {
            if (breathoPopup) {
                breathoPopup.remove();
                breathoPopup = null;
            }
        }

        // Close popup when clicking anywhere else
        document.addEventListener('click', function(e) {
            if (!e.target.closest('.breatho-circle-clickable')) {
                hideBreathoPopup();
            }
        });

        // Load more functionality
        document.addEventListener('DOMContentLoaded', function() {
            const loadMoreHistoricalBtn = document.getElementById('load-more-historical-btn');
            const loadMoreFutureBtn = document.getElementById('load-more-future-btn');
            const loadMoreFutureBtnMobile = document.getElementById('load-more-future-btn-mobile');
            const today = new Date().toISOString().split('T')[0];

            // Historical data loading
            if (loadMoreHistoricalBtn) {
                loadMoreHistoricalBtn.addEventListener('click', function() {
                    const currentOffset = parseInt(this.getAttribute('data-offset'));

                    // Show loading state
                    const originalText = this.innerHTML;
                    this.disabled = true;
                    this.innerHTML = '<div class="loading-spinner mr-2"></div> Loading...';

                    // Make AJAX request
                    fetch('', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/x-www-form-urlencoded',
                            },
                            body: `action=load_more_historical&offset_days=${currentOffset}`
                        })
                        .then(response => response.json())
                        .then(data => {
                            if (data.success && data.data.length > 0) {
                                // Add to desktop view (at the top of tbody)
                                const desktopTbody = document.getElementById('desktop-performance-tbody');
                                let desktopHtml = '';
                                data.data.forEach((item) => {
                                    desktopHtml += renderDesktopPerformanceRow(item, today);
                                });
                                desktopTbody.innerHTML = desktopHtml + desktopTbody.innerHTML;

                                // Re-attach event listeners to all table rows after HTML update
                                const allTableRows = document.querySelectorAll('.table-row[data-date-id]');
                                allTableRows.forEach(function(row) {
                                    const dateId = row.getAttribute('data-date-id');
                                    // Remove any existing listeners by cloning the element
                                    const newRow = row.cloneNode(true);
                                    row.parentNode.replaceChild(newRow, row);
                                    // Add fresh event listener
                                    newRow.addEventListener('click', function(e) {
                                        window.toggleDrivers(dateId);
                                    });
                                });

                                // Re-initialize comment inputs for new content
                                initializeCommentInputs();

                                // Add to mobile view (at the top)
                                const mobileContainer = document.getElementById('mobile-performance-container');
                                let mobileHtml = '';
                                data.data.forEach((item) => {
                                    mobileHtml += renderMobilePerformanceCard(item, today);
                                });
                                mobileContainer.innerHTML = mobileHtml + mobileContainer.innerHTML;

                                // Update offset for next load
                                this.setAttribute('data-offset', currentOffset + 3);

                                // Hide button if no more data
                                if (!data.has_more || data.data.length < 3) {
                                    this.style.display = 'none';
                                }
                            } else {
                                // No more data
                                this.innerHTML = 'No more historical data';
                                this.disabled = true;
                            }
                        })
                        .catch(error => {
                            console.error('Error loading more historical data:', error);
                            this.innerHTML = 'Error loading data. Try again.';
                        })
                        .finally(() => {
                            if (!this.innerHTML.includes('No more') && !this.innerHTML.includes('Error')) {
                                this.disabled = false;
                                this.innerHTML = originalText;
                            }
                        });
                });
            }

            // Function to handle future data loading (shared between desktop and mobile)
            function handleFutureDataLoad(button) {
                const currentOffset = parseInt(button.getAttribute('data-offset'));

                // Show loading state
                const originalText = button.innerHTML;
                button.disabled = true;
                button.innerHTML = '<div class="loading-spinner mr-2"></div> Loading...';

                // Make AJAX request
                fetch('', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/x-www-form-urlencoded',
                        },
                        body: `action=load_more_future&offset_days=${currentOffset}`
                    })
                    .then(response => response.json())
                    .then(data => {
                        if (data.success && data.data.length > 0) {
                            // Add to desktop view (at the bottom of tbody)
                            const desktopTbody = document.getElementById('desktop-performance-tbody');
                            let desktopHtml = '';
                            data.data.forEach((item) => {
                                desktopHtml += renderDesktopPerformanceRow(item, today);
                            });
                            desktopTbody.innerHTML = desktopTbody.innerHTML + desktopHtml;

                            // Re-attach event listeners to all table rows after HTML update
                            const allTableRows = document.querySelectorAll('.table-row[data-date-id]');
                            allTableRows.forEach(function(row) {
                                const dateId = row.getAttribute('data-date-id');
                                // Remove any existing listeners by cloning the element
                                const newRow = row.cloneNode(true);
                                row.parentNode.replaceChild(newRow, row);
                                // Add fresh event listener
                                newRow.addEventListener('click', function(e) {
                                    window.toggleDrivers(dateId);
                                });
                            });

                            // Re-initialize comment inputs for new content
                            initializeCommentInputs();

                            // Add to mobile view (at the bottom)
                            const mobileContainer = document.getElementById('mobile-performance-container');
                            let mobileHtml = '';
                            data.data.forEach((item) => {
                                mobileHtml += renderMobilePerformanceCard(item, today);
                            });
                            mobileContainer.innerHTML = mobileContainer.innerHTML + mobileHtml;

                            // Update offset for both buttons
                            const newOffset = currentOffset + 3;
                            if (loadMoreFutureBtn) loadMoreFutureBtn.setAttribute('data-offset', newOffset);
                            if (loadMoreFutureBtnMobile) loadMoreFutureBtnMobile.setAttribute('data-offset', newOffset);

                            // Hide both buttons if no more data
                            if (!data.has_more || data.data.length < 3) {
                                if (loadMoreFutureBtn) loadMoreFutureBtn.style.display = 'none';
                                if (loadMoreFutureBtnMobile) loadMoreFutureBtnMobile.style.display = 'none';
                            }
                        } else {
                            // No more data
                            button.innerHTML = 'No more future data';
                            button.disabled = true;
                            // Also disable the other button
                            const otherButton = button.id === 'load-more-future-btn' ? loadMoreFutureBtnMobile : loadMoreFutureBtn;
                            if (otherButton) {
                                otherButton.innerHTML = 'No more future data';
                                otherButton.disabled = true;
                            }
                        }
                    })
                    .catch(error => {
                        console.error('Error loading more future data:', error);
                        button.innerHTML = 'Error loading data. Try again.';
                    })
                    .finally(() => {
                        if (!button.innerHTML.includes('No more') && !button.innerHTML.includes('Error')) {
                            button.disabled = false;
                            button.innerHTML = originalText;
                        }
                    });
            }

            // Future data loading - Desktop
            if (loadMoreFutureBtn) {
                loadMoreFutureBtn.addEventListener('click', function() {
                    handleFutureDataLoad(this);
                });
            }

            // Future data loading - Mobile
            if (loadMoreFutureBtnMobile) {
                loadMoreFutureBtnMobile.addEventListener('click', function() {
                    handleFutureDataLoad(this);
                });
            }

            // Historical arrivals data loading
            console.log('🔍 Looking for load-more-historical-arrivals-btn...');
            const loadMoreHistoricalArrivalsBtn = document.getElementById('load-more-historical-arrivals-btn');
            console.log('📍 Button found:', loadMoreHistoricalArrivalsBtn);

            if (loadMoreHistoricalArrivalsBtn) {
                console.log('✅ Adding event listener to historical arrivals button');
                loadMoreHistoricalArrivalsBtn.addEventListener('click', function() {
                    console.log('🚀 Historical arrivals button clicked!');
                    const currentOffset = parseInt(this.getAttribute('data-offset'));
                    console.log('📊 Current offset:', currentOffset);

                    // Show loading state
                    const originalText = this.innerHTML;
                    this.disabled = true;
                    this.innerHTML = '<div class="loading-spinner mr-2"></div> Loading...';
                    console.log('⏳ Loading state set');

                    // Make AJAX request
                    console.log('📡 Making AJAX request with action=load_more_historical_arrivals&offset_days=' + currentOffset);
                    fetch('', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/x-www-form-urlencoded',
                            },
                            body: `action=load_more_historical_arrivals&offset_days=${currentOffset}`
                        })
                        .then(response => {
                            console.log('📥 Response received:', response.status, response.statusText);
                            return response.json();
                        })
                        .then(data => {
                            console.log('📋 Data received:', data);
                            if (data.success && data.data.length > 0) {
                                console.log('✅ Data is valid, processing...');
                                // Find the Port Arrivals Analysis table body
                                const arrivalsTableBody = document.querySelector('#desktop-arrivals-tbody');
                                console.log('🎯 Arrivals table body found:', arrivalsTableBody);

                                if (arrivalsTableBody) {
                                    console.log('📝 Adding new data to table...');
                                    // Add new data to the table (reverse order to maintain chronological sequence)
                                    // Since we're adding historical data, we want oldest first
                                    const reversedData = [...data.data].reverse();
                                    reversedData.forEach((dayData, index) => {
                                        console.log(`📅 Processing day ${index + 1}:`, dayData);
                                        const dayHtml = renderPortArrivalsTableRow(dayData);
                                        console.log('🏗️ Generated HTML length:', dayHtml.length);
                                        arrivalsTableBody.insertAdjacentHTML('afterbegin', dayHtml);
                                    });

                                    // Also add mobile cards
                                    console.log('📱 Adding mobile cards...');
                                    const mobileContainer = document.querySelector('#mobile-arrivals-container');
                                    console.log('📱 Mobile container found:', mobileContainer);
                                    if (mobileContainer) {
                                        reversedData.forEach((dayData, index) => {
                                            console.log(`📱 Processing mobile card ${index + 1}:`, dayData);
                                            const mobileHtml = renderPortArrivalsMobileCard(dayData);
                                            console.log('📱 Generated mobile HTML length:', mobileHtml.length);
                                            mobileContainer.insertAdjacentHTML('afterbegin', mobileHtml);
                                        });
                                    }

                                    // Re-attach event listeners to all table rows after HTML update
                                    console.log('🔗 Re-attaching event listeners to new rows...');
                                    const allArrivalsRows = document.querySelectorAll('#desktop-arrivals-tbody .table-row[data-date-id]');
                                    allArrivalsRows.forEach(function(row) {
                                        const dateId = row.getAttribute('data-date-id');
                                        console.log('🎯 Attaching listener to row:', dateId);
                                        // Remove any existing listeners by cloning the element
                                        const newRow = row.cloneNode(true);
                                        row.parentNode.replaceChild(newRow, row);
                                        // Add fresh event listener
                                        newRow.addEventListener('click', function(e) {
                                            console.log('🖱️ Row clicked:', dateId);
                                            window.toggleDrivers(dateId);
                                        });
                                    });

                                    // Load charts for any newly added rows that are expanded by default
                                    const expandedHistoricalRows = document.querySelectorAll('.expandable-row.show');
                                    expandedHistoricalRows.forEach(function(row) {
                                        const rowId = row.id;
                                        if (rowId && rowId.includes('arrivals-') && rowId.includes('_arrivals')) {
                                            // Extract dateId from row ID (format: arrivals-YYYY_MM_DD_arrivals)
                                            const dateId = rowId.replace('arrivals-', '');
                                            const dateParts = dateId.replace('_arrivals', '').split('_');
                                            if (dateParts.length === 3) {
                                                const date = dateParts.join('-'); // Convert to YYYY-MM-DD format
                                                // Check if charts already exist to avoid duplicates
                                                const unloaderCanvas = document.getElementById('unloaderChart-' + dateId);
                                                const shed5Canvas = document.getElementById('shed5Chart-' + dateId);
                                                
                                                if (unloaderCanvas && !arrivalCharts['unloaderChart-' + dateId]) {
                                                    setTimeout(() => {
                                                        loadPortArrivalChart(dateId, date, 'unloader');
                                                    }, 100);
                                                }
                                                if (shed5Canvas && !arrivalCharts['shed5Chart-' + dateId]) {
                                                    setTimeout(() => {
                                                        loadPortArrivalChart(dateId, date, 'shed5');
                                                    }, 200);
                                                }
                                            }
                                        }
                                    });

                                    // Update offset
                                    const newOffset = currentOffset + 3;
                                    console.log('🔄 Updating offset from', currentOffset, 'to', newOffset);
                                    this.setAttribute('data-offset', newOffset);

                                    // Hide button if no more data
                                    if (!data.has_more || data.data.length < 3) {
                                        console.log('🚫 No more data, hiding button');
                                        this.style.display = 'none';
                                    }
                                } else {
                                    console.error('❌ Arrivals container not found!');
                                }
                            } else {
                                console.log('⚠️ No more data available');
                                // No more data
                                this.innerHTML = 'No more historical arrivals';
                                this.disabled = true;
                            }
                        })
                        .catch(error => {
                            console.error('💥 Error loading more historical arrivals:', error);
                            this.innerHTML = 'Error loading data. Try again.';
                        })
                        .finally(() => {
                            console.log('🏁 Request completed');
                            if (!this.innerHTML.includes('No more') && !this.innerHTML.includes('Error')) {
                                this.disabled = false;
                                this.innerHTML = originalText;
                            }
                        });
                });
            } else {
                console.error('❌ load-more-historical-arrivals-btn not found in DOM!');
                console.log('🔍 Available buttons with "load" in ID:');
                document.querySelectorAll('[id*="load"]').forEach(btn => {
                    console.log('  - ID:', btn.id, 'Element:', btn);
                });
            }

        });

        // Helper function to render port arrivals table row HTML
        function renderPortArrivalsTableRow(dayData) {

            const date = dayData.date;
            const totalArrivals = dayData.total_arrivals || 0;
            const avgWaitTime = dayData.avg_wait_time || 'N/A';
            const avgUnloadTime = dayData.avg_unload_time || 'N/A';
            const flowMetrics = dayData.flow_metrics || {};
            const flowScore = flowMetrics.flow_score || 'N/A';

            // Format date for display
            const dateObj = new Date(date);
            const formattedDate = dateObj.toLocaleDateString('en-AU', {
                day: '2-digit',
                month: 'short',
                year: 'numeric'
            });
            const dayOfWeek = dateObj.toLocaleDateString('en-AU', {
                weekday: 'long'
            });

            // Determine if this is a past date (for styling)
            const today = new Date().toISOString().split('T')[0];
            const isPast = date < today;
            const rowClass = isPast ? 'opacity-60' : '';

            // Determine performance class based on flow score (matching PHP logic)
            let performanceClass = 'performance-no-data';
            if (flowScore !== 'N/A') {
                if (flowScore >= 80) {
                    performanceClass = 'performance-excellent';
                } else if (flowScore >= 60) {
                    performanceClass = 'performance-good';
                } else {
                    performanceClass = 'performance-poor';
                }
            }

            // Determine flow score badge color
            let flowBadgeClass = 'bg-gray-600';
            if (flowScore !== 'N/A') {
                if (flowScore >= 80) {
                    flowBadgeClass = 'bg-green-600';
                } else if (flowScore >= 60) {
                    flowBadgeClass = 'bg-yellow-600';
                } else {
                    flowBadgeClass = 'bg-red-600';
                }
            }

            const dateId = date.replace(/-/g, '_') + '_arrivals';

            console.log('📊 Extracted data:', {
                date,
                formattedDate,
                dayOfWeek,
                totalArrivals,
                avgWaitTime,
                avgUnloadTime,
                flowScore,
                flowBadgeClass
            });

            let html = `
                <tr class="table-row ${rowClass} ${performanceClass}" data-date-id="${dateId}" style="cursor: pointer;">
                    <td class="px-4 py-4 whitespace-nowrap">
                        <div class="flex items-center">
                            <svg class="w-4 h-4 mr-2 expand-icon text-secondary" id="icon-${dateId}" fill="none" stroke="currentColor" viewBox="0 0 24 24" style="transform: rotate(0deg);">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/>
                            </svg>
                            <div class="text-sm font-medium">${formattedDate}</div>
                            <div class="ml-2 text-xs text-secondary">${dayOfWeek}</div>
                        </div>
                    </td>
                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center font-medium">
                        <span class="bg-blue-600 text-white px-2 py-1 rounded text-xs font-medium">${totalArrivals}</span>
                    </td>
                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center">
                        <span class="text-white">${avgWaitTime}</span>
                    </td>
                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center">
                        <span class="${flowBadgeClass} text-white px-2 py-1 rounded text-xs font-medium">
                            ${flowScore}${flowScore !== 'N/A' ? '%' : ''}
                        </span>
                    </td>
                </tr>
                
                <!-- Expandable row for truck arrival details -->
                <tr id="arrivals-${dateId}" class="expandable-row">
                    <td colspan="4" class="px-4 py-4">
                        <div class="bg-slate-800 bg-opacity-50 rounded-lg p-4">
                            <h4 class="text-sm font-semibold mb-3 text-accent-400">Port Arrival Details for ${formattedDate}</h4>
                            <h5 class="text-sm font-semibold mb-3 text-accent-400">Unloader Transactions</h5>
                            
                            <!-- Summary Statistics -->
                            <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                                <!-- Total Arrivals Card -->
                                <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                    <div class="flex items-center justify-between">
                                        <div>
                                            <p class="text-sm text-secondary">Total Arrivals</p>
                                            <p class="text-2xl font-bold text-white">${totalArrivals}</p>
                                        </div>
                                        <div class="p-2 bg-blue-600 bg-opacity-20 rounded-lg">
                                            <svg class="w-6 h-6 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7v8a2 2 0 002 2h6M8 7V5a2 2 0 012-2h4.586a1 1 0 01.707.293l4.414 4.414a1 1 0 01.293.707V15a2 2 0 01-2 2v0a2 2 0 01-2-2v-2a2 2 0 00-2-2H8z"/>
                                            </svg>
                                        </div>
                                    </div>
                                </div>
                                
                                <!-- Avg Wait Time Card -->
                                <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                    <div class="flex items-center justify-between">
                                        <div>
                                            <p class="text-sm text-secondary">Avg Wait Time</p>
                                            <p class="text-2xl font-bold text-white">${avgWaitTime}</p>
                                        </div>
                                        <div class="p-2 bg-yellow-600 bg-opacity-20 rounded-lg">
                                            <svg class="w-6 h-6 text-yellow-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/>
                                            </svg>
                                        </div>
                                    </div>
                                </div>
                                
                                <!-- Avg Unload Time Card -->
                                <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                    <div class="flex items-center justify-between">
                                        <div>
                                            <p class="text-sm text-secondary">Avg Unload Time</p>
                                            <p class="text-2xl font-bold text-white">${avgUnloadTime}</p>
                                        </div>
                                        <div class="p-2 bg-green-600 bg-opacity-20 rounded-lg">
                                            <svg class="w-6 h-6 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/>
                                            </svg>
                                        </div>
                                    </div>
                                </div>
                            </div>`;

            // Add flow metrics if available
            if (flowScore !== 'N/A') {
                html += `
                    <!-- Additional Flow Metrics -->
                    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
                        <!-- Switch Rate Card -->
                        <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                            <div class="flex items-center justify-between">
                                <div>
                                    <p class="text-sm text-secondary">Switch Rate - Lower = better efficiency</p>
                                    <p class="text-2xl font-bold text-white">${flowMetrics.switch_rate}%</p>
                                    <p class="text-xs text-gray-300 mt-1">Product/mine site changes between trucks.</p>
                                </div>
                                <div class="p-2 bg-red-600 bg-opacity-20 rounded-lg">
                                    <svg class="w-6 h-6 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4"/>
                                    </svg>
                                </div>
                            </div>
                        </div>
                        
                        <!-- Longest Streak Card -->
                        <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                            <div class="flex items-center justify-between">
                                <div>
                                    <p class="text-sm text-secondary">Longest Streak - Higher = better</p>
                                    <p class="text-2xl font-bold text-white">${flowMetrics.longest_streak}</p>
                                    <p class="text-xs text-gray-300 mt-1">Max consecutive trucks with same product & mine site.</p>
                                </div>
                                <div class="p-2 bg-purple-600 bg-opacity-20 rounded-lg">
                                    <svg class="w-6 h-6 text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"/>
                                    </svg>
                                </div>
                            </div>
                        </div>
                        
                        <!-- Gap Variation Card -->
                        <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                            <div class="flex items-center justify-between">
                                <div>
                                    <p class="text-sm text-secondary">Gap Variation - Lower = more consistent</p>
                                    <p class="text-2xl font-bold text-white">${flowMetrics.gap_cv}%</p>
                                    <p class="text-xs text-gray-300 mt-1">Timing consistency between trucks.</p>
                                </div>
                                <div class="p-2 bg-indigo-600 bg-opacity-20 rounded-lg">
                                    <svg class="w-6 h-6 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/>
                                    </svg>
                                </div>
                            </div>
                        </div>
                        
                        <!-- Flow Score Card -->
                        <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                            <div class="flex items-center justify-between">
                                <div>
                                    <p class="text-sm text-secondary">Flow Score - Overall efficiency</p>
                                    <p class="text-2xl font-bold text-white">${flowScore}%</p>
                                    <p class="text-xs text-gray-300 mt-1">Timing (40%) + Switches (30%) + Streaks (30%).</p>
                                </div>
                                <div class="p-2 bg-cyan-600 bg-opacity-20 rounded-lg">
                                    <svg class="w-6 h-6 text-cyan-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4M7.835 4.697a3.42 3.42 0 001.946-.806 3.42 3.42 0 014.438 0 3.42 3.42 0 001.946.806 3.42 3.42 0 013.138 3.138 3.42 3.42 0 00.806 1.946 3.42 3.42 0 010 4.438 3.42 3.42 0 00-.806 1.946 3.42 3.42 0 01-3.138 3.138 3.42 3.42 0 00-1.946.806 3.42 3.42 0 01-4.438 0 3.42 3.42 0 00-1.946-.806 3.42 3.42 0 01-3.138-3.138 3.42 3.42 0 00-.806-1.946 3.42 3.42 0 010-4.438 3.42 3.42 0 00.806-1.946 3.42 3.42 0 013.138-3.138z"/>
                                    </svg>
                                </div>
                           </div>
                        </div>
                    </div>`;
            }

            // Add transaction table if data is available

            // Add Unloader Chart (Shed 4 & 13) after flow metrics and before transactions table
            html += `
                <!-- Port Arrivals by Time Chart - Unloader (Shed 4 & 13) -->
                <div class="mt-6">
                    <hr class="border-gray-600 mb-4">
                    <h5 class="text-sm font-semibold mb-3 text-accent-400">Unloader Arrivals by Time - ${formattedDate}</h5>
                    <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                        <div class="chart-container" style="position: relative; height: 300px;">
                            <canvas id="unloaderChart-${dateId}"></canvas>
                        </div>
                    </div>
                </div>`;

            if (dayData.day_data && dayData.day_data.all_transactions && dayData.day_data.all_transactions.length > 0) {
                html += `
                    <!-- Individual Unloader Transactions Table -->
                    <div class="mt-6">
                        <div class="overflow-x-auto">
                            <table class="w-full min-w-max text-sm">
                                <thead>
                                    <tr class="bg-gray-700 text-xs font-medium text-gray-300 uppercase tracking-wider">
                                        <th class="px-3 py-2 text-left border-r border-gray-600">ID</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Shed</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Truck</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Mine Site</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Product</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Loaded</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Slip Lane</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Unloader In</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Unloader Out</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Gap</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Wait Time</th>
                                        <th class="px-3 py-2 text-center">Unload Time</th>
                                    </tr>
                                </thead>
                                <tbody>`;

                // Sort transactions by slip lane time for gap calculation (same as PHP)
                const sortedTransactions = [...dayData.day_data.all_transactions].sort((a, b) => {
                    const timeA = a.trans_date_time_slip_lane || a.trans_date_time_in || '';
                    const timeB = b.trans_date_time_slip_lane || b.trans_date_time_in || '';
                    return new Date(timeA) - new Date(timeB);
                });

                sortedTransactions.forEach((transaction, index) => {
                    // Format time to match PHP formatting (HH:MM only, no date)
                    const formatTimeOnly = (dateStr) => {
                        if (!dateStr) return '-';
                        try {
                            const date = new Date(dateStr);
                            if (isNaN(date.getTime())) return '-';

                            const hours = String(date.getHours()).padStart(2, '0');
                            const minutes = String(date.getMinutes()).padStart(2, '0');

                            return `${hours}:${minutes}`;
                        } catch (e) {
                            return '-';
                        }
                    };

                    // Get wait time badge class (matching PHP function exactly)
                    const getWaitTimeBadgeClass = (waitTime) => {
                        if (!waitTime || waitTime === '-' || waitTime === 'N/A' || waitTime === '') {
                            return 'bg-gray-600 text-white px-2 py-1 rounded text-xs font-medium';
                        }

                        let minutes = 0;
                        const timeStr = waitTime.toString();

                        // Handle time format like "00:05:30" (HH:MM:SS)
                        const hhmmssMatch = timeStr.match(/^(\d{1,2}):(\d{2}):(\d{2})$/);
                        if (hhmmssMatch) {
                            const hours = parseInt(hhmmssMatch[1]);
                            const mins = parseInt(hhmmssMatch[2]);
                            const seconds = parseInt(hhmmssMatch[3]);
                            minutes = (hours * 60) + mins + (seconds >= 30 ? 1 : 0); // Round up if 30+ seconds
                        }
                        // Handle time format like "05:30" (MM:SS)
                        else {
                            const mmssMatch = timeStr.match(/^(\d{1,2}):(\d{2})$/);
                            if (mmssMatch) {
                                const mins = parseInt(mmssMatch[1]);
                                const seconds = parseInt(mmssMatch[2]);
                                minutes = mins + (seconds >= 30 ? 1 : 0); // Round up if 30+ seconds
                            }
                            // Handle different text formats: "5m", "2h 30m", "90m", etc.
                            else {
                                const hoursMinutesMatch = timeStr.match(/(\d+)h\s*(\d+)m/);
                                if (hoursMinutesMatch) {
                                    minutes = (parseInt(hoursMinutesMatch[1]) * 60) + parseInt(hoursMinutesMatch[2]);
                                } else {
                                    const hoursMatch = timeStr.match(/(\d+)h/);
                                    if (hoursMatch) {
                                        minutes = parseInt(hoursMatch[1]) * 60;
                                    } else {
                                        const minutesMatch = timeStr.match(/(\d+)m/);
                                        if (minutesMatch) {
                                            minutes = parseInt(minutesMatch[1]);
                                        } else if (!isNaN(parseFloat(timeStr))) {
                                            // Assume it's already in minutes
                                            minutes = parseInt(timeStr);
                                        }
                                    }
                                }
                            }
                        }

                        // Determine badge class based on minutes (matching PHP logic exactly)
                        if (minutes <= 4) {
                            return 'bg-green-600 text-white px-2 py-1 rounded text-xs font-medium';
                        } else if (minutes <= 7) {
                            return 'bg-yellow-600 text-white px-2 py-1 rounded text-xs font-medium';
                        } else {
                            return 'bg-red-600 text-white px-2 py-1 rounded text-xs font-medium';
                        }
                    };

                    // Get row color based on mine site and product combination
                    const getTruckRowColor = (mineSite, product) => {
                        const colorMap = {
                            'iron-ridge-hg-lump': '#147AF3',
                            'iron-ridge-hg-fines': '#94C5FF',
                            'shine-hg-fines': '#FF5370',
                            'shine-hg-lump': '#FF9EB3',
                            'shine-lg-lump': '#FFD76D',
                            'shine-lg-fines': '#FFEBB3',
                            'beebyn-w11-hg-fines': '#2BCD72',
                            'beebyn-w11-hg-lump': '#95E6B8',
                            'beebyn-w11-lg-fines': '#4b53bb',
                            'beebyn-w11-lg-lump': '#929bdd'
                        };

                        // Normalize mine site and product
                        const normalizedMineSite = mineSite ? mineSite.toLowerCase().replace(/[\s-]/g, '-') : '';
                        const normalizedProduct = product ? product.toLowerCase().replace(/\s/g, '-') : '';
                        const key = normalizedMineSite + '-' + normalizedProduct;

                        return colorMap[key] || '#3C3C3C'; // Default gray for unknown combinations
                    };

                    const slipLaneTime = formatTimeOnly(transaction.trans_date_time_slip_lane);
                    const unloaderInTime = formatTimeOnly(transaction.trans_date_time_in);
                    const unloaderOutTime = formatTimeOnly(transaction.trans_date_time_out);
                    const loadedTime = formatTimeOnly(transaction.trans_ini_contact_date_time);
                    const rowColor = getTruckRowColor(transaction.mine_site_name, transaction.trans_product);
                    const waitTimeBadgeClass = getWaitTimeBadgeClass(transaction.wait_time);

                    // Calculate GAP between current and previous truck (like Gap CV calculation)
                    let gapTime = '-';
                    if (index > 0) {
                        // Get previous truck's time (prefer slip lane, fallback to unloader in)
                        const prevTime = sortedTransactions[index - 1].trans_date_time_slip_lane || sortedTransactions[index - 1].trans_date_time_in;
                        // Get current truck's time (prefer slip lane, fallback to unloader in)
                        const currTime = transaction.trans_date_time_slip_lane || transaction.trans_date_time_in;

                        if (prevTime && currTime) {
                            const prevDateTime = new Date(prevTime);
                            const currDateTime = new Date(currTime);
                            const gapSeconds = Math.floor((currDateTime - prevDateTime) / 1000);

                            if (gapSeconds >= 0) {
                                // Round to nearest minute based on 30-second threshold
                                const totalMinutes = Math.round(gapSeconds / 60);
                                const hours = Math.floor(totalMinutes / 60);
                                const minutes = totalMinutes % 60;

                                // Format as HH:MM
                                gapTime = String(hours).padStart(2, '0') + ':' + String(minutes).padStart(2, '0');
                            }
                        }
                    } else {
                        // First truck has no previous truck
                        gapTime = '-';
                    }

                    html += `
                        <tr class="border-b border-gray-600 hover:bg-gray-700" style="background-color: ${rowColor}20; border-left: 4px solid ${rowColor};">
                            <td class="px-3 py-2 font-medium text-white border-r border-gray-600">${transaction.trans_id || '-'}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${transaction.trans_shed || '-'}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${transaction.trans_truck || '-'}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600" style="color: ${rowColor}; font-weight: 600;">${transaction.mine_site_name || '-'}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600" style="color: ${rowColor}; font-weight: 600;">${transaction.trans_product || '-'}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${loadedTime}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${slipLaneTime}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${unloaderInTime}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${unloaderOutTime}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${gapTime}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                <span class="${waitTimeBadgeClass}">${transaction.wait_time || '-'}</span>
                            </td>
                            <td class="px-3 py-2 text-center text-gray-300">${transaction.unload_time || '-'}</td>
                        </tr>`;
                });

                html += `
                                </tbody>
                            </table>
                        </div>
                    </div>`;
            } else {
                html += `
                    <div class="mt-6">
                        <h5 class="text-sm font-semibold mb-3 text-accent-400">Unloader Transactions</h5>
                        <p class="text-sm text-secondary">No unloader transaction data available for this date.</p>
                    </div>`;
            }

            // Add Shed5 Transactions Table

            if (dayData.shed5_data && dayData.shed5_data.all_transactions && dayData.shed5_data.all_transactions.length > 0) {
                // Calculate Shed5 metrics for JavaScript
                const shed5TotalArrivals = dayData.shed5_data.all_transactions.length;

                // Calculate average unload time
                const shed5UnloadTimes = dayData.shed5_data.all_transactions
                    .map(t => t.unload_time)
                    .filter(time => time && time !== '-' && time !== 'N/A');
                const shed5AvgUnloadTime = shed5UnloadTimes.length > 0 ? window.calculateJSAverageTime(shed5UnloadTimes) : 'N/A';

                // Calculate average gap time
                const sortedShed5ForGap = [...dayData.shed5_data.all_transactions].sort((a, b) => {
                    const timeA = a.trans_date_time_slip_lane || a.trans_date_time_in || '';
                    const timeB = b.trans_date_time_slip_lane || b.trans_date_time_in || '';
                    return new Date(timeA) - new Date(timeB);
                });

                const shed5GapTimes = [];
                for (let i = 1; i < sortedShed5ForGap.length; i++) {
                    const prevTime = sortedShed5ForGap[i - 1].trans_date_time_slip_lane || sortedShed5ForGap[i - 1].trans_date_time_in;
                    const currTime = sortedShed5ForGap[i].trans_date_time_slip_lane || sortedShed5ForGap[i].trans_date_time_in;

                    if (prevTime && currTime) {
                        const gapSeconds = (new Date(currTime) - new Date(prevTime)) / 1000;
                        if (gapSeconds >= 0) {
                            const totalMinutes = Math.round(gapSeconds / 60);
                            const hours = Math.floor(totalMinutes / 60);
                            const minutes = totalMinutes % 60;
                            shed5GapTimes.push(`${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}`);
                        }
                    }
                }
                const shed5AvgGapTime = shed5GapTimes.length > 0 ? window.calculateJSAverageTime(shed5GapTimes) : 'N/A';

                html += `
                    <!-- Shed5 Transactions Table -->
                    <div class="mt-6">
                        <h5 class="text-sm font-semibold mb-3 text-accent-400">Shed5 Transactions</h5>
                        
                        <!-- Shed5 Summary Cards -->
                        <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                            <!-- Total Arrivals Card -->
                            <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                <div class="flex items-center justify-between">
                                    <div>
                                        <p class="text-sm text-secondary">Total Arrivals</p>
                                        <p class="text-2xl font-bold text-white">${shed5TotalArrivals}</p>
                                    </div>
                                    <div class="p-2 bg-blue-600 bg-opacity-20 rounded-lg">
                                        <svg class="w-6 h-6 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7v8a2 2 0 002 2h6M8 7V5a2 2 0 012-2h4.586a1 1 0 01.707.293l4.414 4.414a1 1 0 01.293.707V15a2 2 0 01-2 2v0a2 2 0 01-2-2v-2a2 2 0 00-2-2H8z"/>
                                        </svg>
                                    </div>
                                </div>
                            </div>
                            
                            <!-- Avg Unload Time Card -->
                            <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                <div class="flex items-center justify-between">
                                    <div>
                                        <p class="text-sm text-secondary">Avg Unload Time</p>
                                        <p class="text-2xl font-bold text-white">${shed5AvgUnloadTime}</p>
                                    </div>
                                    <div class="p-2 bg-green-600 bg-opacity-20 rounded-lg">
                                        <svg class="w-6 h-6 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/>
                                        </svg>
                                    </div>
                                </div>
                            </div>
                            
                            <!-- Avg Gap Card -->
                            <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                <div class="flex items-center justify-between">
                                    <div>
                                        <p class="text-sm text-secondary">Avg Gap</p>
                                        <p class="text-2xl font-bold text-white">${shed5AvgGapTime}</p>
                                    </div>
                                    <div class="p-2 bg-orange-600 bg-opacity-20 rounded-lg">
                                        <svg class="w-6 h-6 text-orange-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                                        </svg>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- Port Arrivals by Time Chart - Shed 5 -->
                        <div class="mt-6 mb-6">
                            <hr class="border-gray-600 mb-4">
                            <h5 class="text-sm font-semibold mb-3 text-accent-400">Shed 5 Arrivals by Time - ${formattedDate}</h5>
                            <div class="bg-slate-700 bg-opacity-50 rounded-lg p-4 border border-gray-600">
                                <div class="chart-container" style="position: relative; height: 300px;">
                                    <canvas id="shed5Chart-${dateId}"></canvas>
                                </div>
                            </div>
                        </div>
                        
                        <div class="overflow-x-auto">
                            <table class="w-full min-w-max text-sm">
                                <thead>
                                    <tr class="bg-gray-700 text-xs font-medium text-gray-300 uppercase tracking-wider">
                                        <th class="px-3 py-2 text-left border-r border-gray-600">ID</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Shed</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Truck</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Mine Site</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Product</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Loaded</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Unloader In</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Unloader Out</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Gap</th>
                                        <th class="px-3 py-2 text-center border-r border-gray-600">Wait Time</th>
                                        <th class="px-3 py-2 text-center">Unload Time</th>
                                    </tr>
                                </thead>
                                <tbody>`;

                // Sort shed5 transactions by slip lane time for gap calculation (same as PHP)
                const sortedShed5Transactions = [...dayData.shed5_data.all_transactions].sort((a, b) => {
                    const timeA = a.trans_date_time_slip_lane || a.trans_date_time_in || '';
                    const timeB = b.trans_date_time_slip_lane || b.trans_date_time_in || '';
                    return new Date(timeA) - new Date(timeB);
                });

                sortedShed5Transactions.forEach((transaction, index) => {
                    // Format time to match PHP formatting (HH:MM only, no date)
                    const formatTimeOnly = (dateStr) => {
                        if (!dateStr) return '-';
                        try {
                            const date = new Date(dateStr);
                            if (isNaN(date.getTime())) return '-';

                            const hours = String(date.getHours()).padStart(2, '0');
                            const minutes = String(date.getMinutes()).padStart(2, '0');

                            return `${hours}:${minutes}`;
                        } catch (e) {
                            return '-';
                        }
                    };

                    // Get wait time badge class (matching PHP function exactly)
                    const getWaitTimeBadgeClass = (waitTime) => {
                        if (!waitTime || waitTime === '-' || waitTime === 'N/A' || waitTime === '') {
                            return 'bg-gray-600 text-white px-2 py-1 rounded text-xs font-medium';
                        }

                        let minutes = 0;
                        const timeStr = waitTime.toString();

                        // Handle time format like "00:05:30" (HH:MM:SS)
                        const hhmmssMatch = timeStr.match(/^(\d{1,2}):(\d{2}):(\d{2})$/);
                        if (hhmmssMatch) {
                            const hours = parseInt(hhmmssMatch[1]);
                            const mins = parseInt(hhmmssMatch[2]);
                            const seconds = parseInt(hhmmssMatch[3]);
                            minutes = (hours * 60) + mins + (seconds >= 30 ? 1 : 0); // Round up if 30+ seconds
                        }
                        // Handle time format like "05:30" (MM:SS)
                        else {
                            const mmssMatch = timeStr.match(/^(\d{1,2}):(\d{2})$/);
                            if (mmssMatch) {
                                const mins = parseInt(mmssMatch[1]);
                                const seconds = parseInt(mmssMatch[2]);
                                minutes = mins + (seconds >= 30 ? 1 : 0); // Round up if 30+ seconds
                            }
                        }

                        // Color coding based on minutes
                        if (minutes >= 0 && minutes <= 4) {
                            return 'bg-green-600 text-white px-2 py-1 rounded text-xs font-medium';
                        } else if (minutes > 4 && minutes <= 7) {
                            return 'bg-yellow-600 text-white px-2 py-1 rounded text-xs font-medium';
                        } else {
                            return 'bg-red-600 text-white px-2 py-1 rounded text-xs font-medium';
                        }
                    };

                    // Calculate gap time (same logic as PHP)
                    let gapTime = '-';
                    if (index > 0) {
                        const prevTime = sortedShed5Transactions[index - 1].trans_date_time_slip_lane || sortedShed5Transactions[index - 1].trans_date_time_in;
                        const currTime = transaction.trans_date_time_slip_lane || transaction.trans_date_time_in;

                        if (prevTime && currTime) {
                            const gapSeconds = (new Date(currTime) - new Date(prevTime)) / 1000;
                            if (gapSeconds >= 0) {
                                const totalMinutes = Math.round(gapSeconds / 60);
                                const hours = Math.floor(totalMinutes / 60);
                                const minutes = totalMinutes % 60;
                                gapTime = `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}`;
                            }
                        }
                    }

                    // Get truck row color
                    const getTruckRowColor = (mineSite, product) => {
                        const normalizedSite = (mineSite || '').toLowerCase().replace(/\s+/g, '');
                        const normalizedProduct = (product || '').toLowerCase();

                        if (normalizedSite.includes('ironridge')) {
                            return normalizedProduct.includes('lump') ? '#147AF3' : '#94C5FF';
                        } else if (normalizedSite.includes('shine')) {
                            if (normalizedProduct.includes('lump')) {
                                return normalizedProduct.includes('lg') ? '#FFD76D' : '#FF5370';
                            } else {
                                return normalizedProduct.includes('lg') ? '#FFEBB3' : '#FF9EB3';
                            }
                        } else if (normalizedSite.includes('beebyn')) {
                            if (normalizedProduct.includes('lump')) {
                                return normalizedProduct.includes('lg') ? '#4b53bb' : '#2BCD72';
                            } else {
                                return normalizedProduct.includes('lg') ? '#929bdd' : '#95E6B8';
                            }
                        } else if (normalizedSite.includes('sandstone')) {
                            return normalizedProduct.includes('lump') ? '#FF9A3C' : '#FFCC9E';
                        }
                        return '#3C3C3C';
                    };

                    const rowColor = getTruckRowColor(transaction.mine_site_name, transaction.trans_product);
                    const waitTimeBadgeClass = getWaitTimeBadgeClass(transaction.wait_time);

                    // Format times
                    const loadedTime = formatTimeOnly(transaction.trans_ini_contact_date_time);
                    const unloaderInTime = formatTimeOnly(transaction.trans_date_time_in);
                    const unloaderOutTime = formatTimeOnly(transaction.trans_date_time_out);

                    html += `
                        <tr class="border-b border-gray-600 hover:bg-gray-700" style="background-color: ${rowColor}20; border-left: 4px solid ${rowColor};">
                            <td class="px-3 py-2 font-medium text-white border-r border-gray-600">${transaction.trans_id || '-'}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${transaction.trans_shed || '-'}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${transaction.trans_truck || '-'}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600" style="color: ${rowColor}; font-weight: 600;">${transaction.mine_site_name || '-'}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600" style="color: ${rowColor}; font-weight: 600;">${transaction.trans_product || '-'}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${loadedTime}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${unloaderInTime}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${unloaderOutTime}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${gapTime}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">
                                <span class="${waitTimeBadgeClass}">${transaction.wait_time || '-'}</span>
                            </td>
                            <td class="px-3 py-2 text-center text-gray-300">${transaction.unload_time || '-'}</td>
                        </tr>`;
                });

                html += `
                                </tbody>
                            </table>
                        </div>
                    </div>`;
            } else {
                html += `
                    <div class="mt-6">
                        <h5 class="text-sm font-semibold mb-3 text-accent-400">Shed5 Transactions</h5>
                        <p class="text-sm text-secondary">No shed5 transaction data available for this date.</p>
                    </div>`;
            }

            html += `
                        </div>
                    </td>
                </tr>`;

            return html;
        }

        // Helper function to render port arrivals mobile card HTML
        function renderPortArrivalsMobileCard(dayData) {

            const date = dayData.date;
            const totalArrivals = dayData.total_arrivals || 0;
            const avgWaitTime = dayData.avg_wait_time || 'N/A';
            const avgUnloadTime = dayData.avg_unload_time || 'N/A';
            const flowMetrics = dayData.flow_metrics || {};
            const flowScore = flowMetrics.flow_score || 'N/A';

            // Format date for display
            const dateObj = new Date(date);
            const formattedDate = dateObj.toLocaleDateString('en-AU', {
                day: '2-digit',
                month: 'short',
                year: 'numeric'
            });
            const dayOfWeek = dateObj.toLocaleDateString('en-AU', {
                weekday: 'long'
            });

            // Determine if this is a past date (for styling)
            const today = new Date().toISOString().split('T')[0];
            const isPast = date < today;
            const isToday = date === today;
            const cardClass = isToday ? 'today-card' : (isPast ? 'opacity-60' : '');

            const dateIdMobile = date.replace(/-/g, '_') + '_arrivals_mobile';
            const todayBadge = isToday ? `
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-accent-500 text-gray-900">
                    Today
                </span>` : '';

            // Calculate unique sheds, mine sites, and products from transaction data
            let uniqueSheds = 0;
            let uniqueMineSites = 0;
            let uniqueProducts = 0;

            if (dayData.day_data && dayData.day_data.all_transactions) {
                const transactions = dayData.day_data.all_transactions;
                uniqueSheds = [...new Set(transactions.map(t => t.trans_shed).filter(Boolean))].length;
                uniqueMineSites = [...new Set(transactions.map(t => t.mine_site_name).filter(Boolean))].length;
                uniqueProducts = [...new Set(transactions.map(t => t.trans_product).filter(Boolean))].length;
            }

            console.log('📱 Mobile card data:', {
                date,
                formattedDate,
                dayOfWeek,
                totalArrivals,
                avgWaitTime,
                avgUnloadTime,
                flowScore,
                uniqueSheds,
                uniqueMineSites,
                uniqueProducts
            });

            let html = `
                <div class="mobile-card ${cardClass}" onclick="toggleMobileArrivals('${dateIdMobile}')">
                    <!-- Card Header -->
                    <div class="flex items-center justify-between mb-3">
                        <div class="flex items-center">
                            <svg class="w-4 h-4 mr-2 expand-icon text-secondary" id="icon-${dateIdMobile}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/>
                            </svg>
                            <div>
                                <h4 class="text-lg font-semibold">${formattedDate} <span class="text-sm text-secondary font-normal">${dayOfWeek}</span></h4>
                            </div>
                        </div>
                        <div class="text-right">
                            ${todayBadge}
                        </div>
                    </div>
                    
                    <!-- Separator -->
                    <div class="border-t border-gray-600 border-opacity-30 mb-4"></div>
                    
                    <!-- Card Content Grid -->
                    <div class="space-y-4">
                        <div>
                            <div class="grid grid-cols-3 gap-4 text-sm">
                                <div class="text-center">
                                    <div class="text-lg font-bold text-white">
                                        <span class="bg-blue-600 text-white px-2 py-1 rounded text-xs font-medium">${totalArrivals}</span>
                                    </div>
                                    <div class="text-xs text-secondary mt-1">Total Arrivals</div>
                                </div>
                                <div class="text-center">
                                    <div class="text-lg font-bold text-white">${avgWaitTime}</div>
                                    <div class="text-xs text-secondary mt-1">Avg Wait Time</div>
                                </div>
                                <div class="text-center">
                                    <div class="text-lg font-bold text-white">`;

            // Add flow score badge with proper color
            if (flowScore !== 'N/A') {
                let flowBadgeClass = 'bg-gray-600';
                if (flowScore >= 80) {
                    flowBadgeClass = 'bg-green-600';
                } else if (flowScore >= 60) {
                    flowBadgeClass = 'bg-yellow-600';
                } else {
                    flowBadgeClass = 'bg-red-600';
                }
                html += `<span class="${flowBadgeClass} text-white px-2 py-1 rounded text-xs font-medium">${flowScore}%</span>`;
            } else {
                html += `<span class="bg-gray-600 text-white px-2 py-1 rounded text-xs font-medium">N/A</span>`;
            }

            html += `
                                    </div>
                                    <div class="text-xs text-secondary mt-1">Flow Score</div>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Expandable Content -->
                    <div id="mobile-arrivals-${dateIdMobile}" class="mobile-expandable">
                        <h5 class="text-sm font-semibold mb-2 text-accent-400">Unloader Transaction Details</h5>`;

            // Add transaction details if available
            if (dayData.day_data && dayData.day_data.all_transactions && dayData.day_data.all_transactions.length > 0) {
                html += `<div class="space-y-2">`;

                // Sort transactions by slip lane time for gap calculation (same as PHP)
                const mobileSortedTransactions = [...dayData.day_data.all_transactions].sort((a, b) => {
                    const timeA = a.trans_date_time_slip_lane || a.trans_date_time_in || '';
                    const timeB = b.trans_date_time_slip_lane || b.trans_date_time_in || '';
                    return new Date(timeA) - new Date(timeB);
                });

                mobileSortedTransactions.forEach((transaction, index) => {
                    // Get row color based on mine site and product combination
                    const getTruckRowColor = (mineSite, product) => {
                        const colorMap = {
                            'iron-ridge-hg-lump': '#147AF3',
                            'iron-ridge-hg-fines': '#94C5FF',
                            'shine-hg-fines': '#FF5370',
                            'shine-hg-lump': '#FF9EB3',
                            'shine-lg-lump': '#FFD76D',
                            'shine-lg-fines': '#FFEBB3',
                            'beebyn-w11-hg-fines': '#2BCD72',
                            'beebyn-w11-hg-lump': '#95E6B8',
                            'beebyn-w11-lg-fines': '#4b53bb',
                            'beebyn-w11-lg-lump': '#929bdd'
                        };

                        const normalizedMineSite = mineSite ? mineSite.toLowerCase().replace(/[\s-]/g, '-') : '';
                        const normalizedProduct = product ? product.toLowerCase().replace(/\s/g, '-') : '';
                        const key = normalizedMineSite + '-' + normalizedProduct;

                        return colorMap[key] || '#3C3C3C';
                    };

                    // Format time to HH:MM only
                    const formatTimeOnly = (dateStr) => {
                        if (!dateStr) return '-';
                        try {
                            const date = new Date(dateStr);
                            if (isNaN(date.getTime())) return '-';
                            const hours = String(date.getHours()).padStart(2, '0');
                            const minutes = String(date.getMinutes()).padStart(2, '0');
                            return `${hours}:${minutes}`;
                        } catch (e) {
                            return '-';
                        }
                    };

                    // Get wait time badge class
                    const getWaitTimeBadgeClass = (waitTime) => {
                        if (!waitTime || waitTime === '-' || waitTime === 'N/A' || waitTime === '') {
                            return 'bg-gray-600 text-white px-2 py-1 rounded text-xs font-medium';
                        }

                        let minutes = 0;
                        const timeStr = waitTime.toString();

                        const hhmmssMatch = timeStr.match(/^(\d{1,2}):(\d{2}):(\d{2})$/);
                        if (hhmmssMatch) {
                            const hours = parseInt(hhmmssMatch[1]);
                            const mins = parseInt(hhmmssMatch[2]);
                            const seconds = parseInt(hhmmssMatch[3]);
                            minutes = (hours * 60) + mins + (seconds >= 30 ? 1 : 0);
                        } else {
                            const mmssMatch = timeStr.match(/^(\d{1,2}):(\d{2})$/);
                            if (mmssMatch) {
                                const mins = parseInt(mmssMatch[1]);
                                const seconds = parseInt(mmssMatch[2]);
                                minutes = mins + (seconds >= 30 ? 1 : 0);
                            }
                        }

                        if (minutes <= 4) {
                            return 'bg-green-600 text-white px-2 py-1 rounded text-xs font-medium';
                        } else if (minutes <= 7) {
                            return 'bg-yellow-600 text-white px-2 py-1 rounded text-xs font-medium';
                        } else {
                            return 'bg-red-600 text-white px-2 py-1 rounded text-xs font-medium';
                        }
                    };

                    const rowColor = getTruckRowColor(transaction.mine_site_name, transaction.trans_product);
                    const waitTimeBadgeClass = getWaitTimeBadgeClass(transaction.wait_time);

                    const loadedTime = formatTimeOnly(transaction.trans_ini_contact_date_time);
                    const slipLaneTime = formatTimeOnly(transaction.trans_date_time_slip_lane);
                    const unloaderInTime = formatTimeOnly(transaction.trans_date_time_in);
                    const unloaderOutTime = formatTimeOnly(transaction.trans_date_time_out);

                    // Calculate GAP between current and previous truck (like Gap CV calculation)
                    let gapTime = '-';
                    if (index > 0) {
                        // Get previous truck's time (prefer slip lane, fallback to unloader in)
                        const prevTime = mobileSortedTransactions[index - 1].trans_date_time_slip_lane || mobileSortedTransactions[index - 1].trans_date_time_in;
                        // Get current truck's time (prefer slip lane, fallback to unloader in)
                        const currTime = transaction.trans_date_time_slip_lane || transaction.trans_date_time_in;

                        if (prevTime && currTime) {
                            const prevDateTime = new Date(prevTime);
                            const currDateTime = new Date(currTime);
                            const gapSeconds = Math.floor((currDateTime - prevDateTime) / 1000);

                            if (gapSeconds >= 0) {
                                // Round to nearest minute based on 30-second threshold
                                const totalMinutes = Math.round(gapSeconds / 60);
                                const hours = Math.floor(totalMinutes / 60);
                                const minutes = totalMinutes % 60;

                                // Format as HH:MM
                                gapTime = String(hours).padStart(2, '0') + ':' + String(minutes).padStart(2, '0');
                            }
                        }
                    } else {
                        // First truck has no previous truck
                        gapTime = '-';
                    }

                    html += `
                        <div class="bg-slate-700 bg-opacity-50 rounded p-3" style="background-color: ${rowColor}20; border-left: 4px solid ${rowColor};">
                            <div class="flex items-center justify-between mb-2">
                                <div class="flex items-center space-x-3">
                                    <span class="text-secondary text-xs w-6">${index + 1}.</span>
                                    <span class="font-medium text-sm">ID: ${transaction.trans_id || '-'}</span>
                                </div>
                                <div class="flex items-center space-x-2">
                                    <span class="bg-blue-600 text-white px-2 py-1 rounded text-xs font-medium">${transaction.trans_shed || '-'}</span>
                                </div>
                            </div>
                            <div class="grid grid-cols-2 gap-2 text-xs text-secondary">
                                <div><strong>Truck:</strong> ${transaction.trans_truck || '-'}</div>
                                <div><strong>Product:</strong> <span style="color: ${rowColor}; font-weight: 600;">${transaction.trans_product || '-'}</span></div>
                                <div><strong>Mine Site:</strong> <span style="color: ${rowColor}; font-weight: 600;">${transaction.mine_site_name || '-'}</span></div>
                                <div><strong>Loaded:</strong> ${loadedTime}</div>
                                <div><strong>Slip Lane:</strong> ${slipLaneTime}</div>
                                <div><strong>Unloader In:</strong> ${unloaderInTime}</div>
                                <div><strong>Unloader Out:</strong> ${unloaderOutTime}</div>
                                <div><strong>Gap:</strong> ${gapTime}</div>
                                <div><strong>Wait Time:</strong> 
                                    <span class="${waitTimeBadgeClass}">${transaction.wait_time || '-'}</span>
                                </div>
                                <div><strong>Unload Time:</strong> ${transaction.unload_time || '-'}</div>
                            </div>
                        </div>`;
                });

                html += `</div>`;
            } else {
                html += `<p class="text-sm text-secondary">No unloader transaction data available for this date.</p>`;
            }

            html += `
                    </div>
                </div>`;

            console.log('✅ Generated mobile card HTML for', date, '- Length:', html.length);
            return html;
        }

        // Helper function to render desktop performance row
        function renderDesktopPerformanceRow(item, today) {
            const date = item.date;
            const dayData = item.day_data;

            const isToday = date === today;
            const isPast = date < today;
            const isFuture = date > today;

            const rowClass = isToday ? 'today-row' : (isPast ? 'opacity-60' : '');

            // Format date
            const formattedDate = new Date(date).toLocaleDateString('en-GB', {
                day: '2-digit',
                month: 'short',
                year: 'numeric'
            });

            // Format day name
            const dayOfWeek = new Date(date).toLocaleDateString('en-GB', {
                weekday: 'long'
            });

            // Calculate OTDR metrics for this date
            let validMatches = 0;
            let range_0_5min = 0;
            let range_5_10min = 0;
            let range_10plus = 0;

            // Build OTDR breakdown object
            const otdrBreakdown = {
                '0-5': 0,
                '5-10': 0,
                '10+': 0
            };

            if (dayData.all_drivers && dayData.all_drivers.length > 0) {
                dayData.all_drivers.forEach(driver => {
                    const bestMatch = driver.difference_best_match;
                    if (bestMatch && bestMatch !== '-' && bestMatch !== '' && bestMatch !== 'could not match') {
                        validMatches++;

                        // Parse time difference
                        const timeParts = bestMatch.split(':');
                        let totalMinutes = 0;

                        if (timeParts.length === 3) {
                            totalMinutes = (parseInt(timeParts[0]) * 60) + parseInt(timeParts[1]) + (parseInt(timeParts[2]) / 60);
                        } else if (timeParts.length === 2) {
                            totalMinutes = parseInt(timeParts[0]) + (parseInt(timeParts[1]) / 60);
                        }

                        // Categorize performance
                        if (totalMinutes <= 5) {
                            range_0_5min++;
                            otdrBreakdown['0-5']++;
                        } else if (totalMinutes <= 10) {
                            range_5_10min++;
                            otdrBreakdown['5-10']++;
                        } else {
                            range_10plus++;
                            otdrBreakdown['10+']++;
                        }
                    }
                });
            }

            // Calculate percentages
            const otdrPercentage = validMatches > 0 ? Math.round(((range_0_5min + range_5_10min) / validMatches) * 100) : 0;
            const range_0_5min_percentage = validMatches > 0 ? Math.round((range_0_5min / validMatches) * 100) : 0;
            const range_5_10min_percentage = validMatches > 0 ? Math.round((range_5_10min / validMatches) * 100) : 0;
            const range_10plus_percentage = validMatches > 0 ? Math.round((range_10plus / validMatches) * 100) : 0;

            // Determine row class based on OTDR performance
            let matchClass = 'performance-no-data';
            if (validMatches > 0) {
                if (otdrPercentage >= 80) {
                    matchClass = 'performance-excellent';
                } else if (otdrPercentage >= 60) {
                    matchClass = 'performance-good';
                } else {
                    matchClass = 'performance-poor';
                }
            }

            // Determine OTDR badge color
            let otdrBadgeClass = 'bg-gray-600'; // default
            if (validMatches > 0) {
                if (otdrPercentage >= 90) {
                    otdrBadgeClass = 'bg-green-600'; // Green for >= 90%
                } else if (otdrPercentage >= 80) {
                    otdrBadgeClass = 'bg-yellow-600'; // Yellow for 80-89%
                } else {
                    otdrBadgeClass = 'bg-red-600'; // Red for < 80%
                }
            }

            const dateId = date.replace(/-/g, '_');
            const todayBadge = isToday ? '<span class="ml-2 inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-accent-500 text-gray-900">Today</span>' : '';

            // Function to calculate OTDR breakdown for specific shift
            function calculateJSOTDRBreakdown(drivers, shiftFilter = null) {
                const breakdown = {
                    '0-5': 0,
                    '5-10': 0,
                    '10+': 0
                };
                let validCount = 0;

                drivers.forEach(driver => {
                    // Filter by shift if specified
                    if (shiftFilter && (driver.shift || '').toUpperCase().trim() !== shiftFilter) {
                        return;
                    }

                    const bestMatch = driver.difference_best_match;
                    if (bestMatch && bestMatch !== '-' && bestMatch !== '' && bestMatch !== 'could not match') {
                        validCount++;

                        const timeParts = bestMatch.split(':');
                        let totalMinutes = 0;

                        if (timeParts.length === 3) {
                            totalMinutes = (parseInt(timeParts[0]) * 60) + parseInt(timeParts[1]) + (parseInt(timeParts[2]) / 60);
                        } else if (timeParts.length === 2) {
                            totalMinutes = parseInt(timeParts[0]) + (parseInt(timeParts[1]) / 60);
                        }

                        if (totalMinutes <= 5) {
                            breakdown['0-5']++;
                        } else if (totalMinutes <= 10) {
                            breakdown['5-10']++;
                        } else {
                            breakdown['10+']++;
                        }
                    }
                });

                return [breakdown, validCount];
            }

            // Function to render OTDR table
            function renderJSOTDRTable(title, breakdown, validCount, formattedDate) {
                const ranges = [
                    ['0-5', '0-5m', 'bg-green-600'],
                    ['5-10', '5-10m', 'bg-yellow-600'],
                    ['10+', '10+', 'bg-red-600']
                ];

                let summaryRows = '';
                ranges.forEach(range => {
                    const key = range[0];
                    const label = range[1];
                    const bgClass = range[2];
                    const count = breakdown[key];
                    const percentage = validCount > 0 ? Math.round((count / validCount) * 100) : 0;

                    summaryRows += `
                        <tr class="border-b border-gray-600">
                            <td class="px-3 py-1 text-center text-white font-medium border-r border-gray-600 ${bgClass}">${label}</td>
                            <td class="px-3 py-1 text-center text-white font-medium border-r border-gray-600">${count}</td>
                            <td class="px-3 py-1 text-center text-white font-medium">${percentage}%</td>
                        </tr>
                    `;
                });

                const totalOtdr = validCount > 0 ? Math.round(((breakdown['0-5'] + breakdown['5-10']) / validCount) * 100) : 0;

                // Determine badge class
                let badgeClass = 'bg-gray-600';
                if (validCount > 0) {
                    if (totalOtdr >= 90) {
                        badgeClass = 'bg-green-600';
                    } else if (totalOtdr >= 80) {
                        badgeClass = 'bg-yellow-600';
                    } else {
                        badgeClass = 'bg-red-600';
                    }
                }

                return `
                    <div class="flex-1 max-w-xs">
                        <table class="w-full text-sm border border-gray-600">
                            <thead>
                                <tr class="bg-gray-700">
                                    <th class="px-3 py-2 text-center text-white font-medium border-b border-r border-gray-600" colspan="3">
                                        ${title}<br>
                                        <span class="text-xs text-gray-300">${formattedDate}</span>
                                    </th>
                                </tr>
                            </thead>
                            <tbody>
                                ${summaryRows}
                                <tr class="bg-gray-700 font-medium">
                                    <td class="px-3 py-2 text-center text-white border-r border-gray-600">Total</td>
                                    <td class="px-3 py-2 text-center text-white border-r border-gray-600">${validCount}</td>
                                    <td class="px-3 py-2 text-center text-white">
                                        <span class="${badgeClass} text-white px-2 py-1 rounded text-xs font-medium">${totalOtdr}%</span>
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                `;
            }

            // Calculate breakdowns for All, DS, and NS
            const [otdrBreakdownAll, validMatchesAll] = calculateJSOTDRBreakdown(dayData.all_drivers || []);
            const [otdrBreakdownDS, validMatchesDS] = calculateJSOTDRBreakdown(dayData.all_drivers || [], 'DS');
            const [otdrBreakdownNS, validMatchesNS] = calculateJSOTDRBreakdown(dayData.all_drivers || [], 'NS');

            // Generate all three OTDR tables
            const allShiftsTable = renderJSOTDRTable('All Shifts OTDR %', otdrBreakdownAll, validMatchesAll, formattedDate);
            const dsShiftTable = renderJSOTDRTable('DS Shift OTDR %', otdrBreakdownDS, validMatchesDS, formattedDate);
            const nsShiftTable = renderJSOTDRTable('NS Shift OTDR %', otdrBreakdownNS, validMatchesNS, formattedDate);

            // Build individual driver rows
            let driverRows = '';
            if (dayData.all_drivers && dayData.all_drivers.length > 0) {
                dayData.all_drivers.forEach(driver => {
                    const shift = (driver.shift || '').toUpperCase().trim();
                    let shiftClass = 'badge-default';

                    // Determine shift class
                    switch (shift) {
                        case 'RNR':
                            shiftClass = 'badge-rnr';
                            break;
                        case 'DS':
                            shiftClass = 'badge-ds';
                            break;
                        case 'NS':
                            shiftClass = 'badge-ns';
                            break;
                        case 'AL':
                            shiftClass = 'badge-al';
                            break;
                        case 'SL':
                            shiftClass = 'badge-sl';
                            break;
                        case 'PL':
                            shiftClass = 'badge-pl';
                            break;
                        case 'SD':
                            shiftClass = 'badge-sd';
                            break;
                        case 'INDUCTION':
                            shiftClass = 'badge-induction';
                            break;
                        case 'AVAILABLE':
                            shiftClass = 'badge-available';
                            break;
                        case 'SUPER':
                            shiftClass = 'badge-super';
                            break;
                        case 'LWOP':
                            shiftClass = 'badge-lwop';
                            break;
                        case 'OFFICE':
                            shiftClass = 'badge-office';
                            break;
                    }

                    // Format time as AM/PM (without seconds)
                    const formattedTime = driver.time ? new Date('1970-01-01T' + driver.time).toLocaleTimeString('en-US', {
                        hour: 'numeric',
                        minute: '2-digit',
                        hour12: true
                    }) : 'N/A';

                    // Format rostered date
                    const formattedRosteredDate = new Date(driver.rostered_date).toLocaleDateString('en-GB');

                    // Determine performance color
                    let performanceClass = 'bg-gray-600';
                    const bestMatch = driver.difference_best_match || '';

                    // Check if this is today and the roster time is in the future
                    let displayMatch = bestMatch;
                    if (isToday && driver.time && bestMatch === 'could not match') {
                        const currentTime = new Date().toTimeString().split(' ')[0]; // Get HH:MM:SS format
                        const rosterTime = driver.time;

                        // If roster time is in the future, show "-" instead of "could not match"
                        if (rosterTime > currentTime) {
                            displayMatch = '-';
                        }
                    }

                    // Format time difference to HH:MM (remove seconds) and add +/- prefix
                    if (displayMatch && displayMatch !== '-' && displayMatch !== '' && displayMatch !== 'could not match') {
                        const timeParts = displayMatch.split(':');
                        if (timeParts.length >= 2) {
                            const formattedTimeDiff = timeParts[0] + ':' + timeParts[1];

                            // Add +/- prefix based on best_match_timing
                            const bestMatchTiming = driver.best_match_timing || '';
                            if (bestMatchTiming === 'late') {
                                displayMatch = '+' + formattedTimeDiff;
                            } else if (bestMatchTiming === 'early') {
                                displayMatch = '-' + formattedTimeDiff;
                            } else {
                                displayMatch = formattedTimeDiff;
                            }
                        }
                    }

                    // Format Prime Mover for future times on today
                    let displayVehicle = driver.VehicleName || '-';
                    if (isToday && driver.time && displayVehicle !== '-') {
                        const currentTime = new Date().toTimeString().split(' ')[0]; // Get HH:MM:SS format
                        const rosterTime = driver.time;

                        // If roster time is in the future, show "-" instead of vehicle name
                        if (rosterTime > currentTime) {
                            displayVehicle = '-';
                        }
                    }

                    if (bestMatch && bestMatch !== '-' && bestMatch !== '' && bestMatch !== 'could not match') {
                        const timeParts = bestMatch.split(':');
                        let totalMinutes = 0;

                        if (timeParts.length === 3) {
                            totalMinutes = (parseInt(timeParts[0]) * 60) + parseInt(timeParts[1]) + (parseInt(timeParts[2]) / 60);
                        } else if (timeParts.length === 2) {
                            totalMinutes = parseInt(timeParts[0]) + (parseInt(timeParts[1]) / 60);
                        }

                        if (totalMinutes <= 5) {
                            performanceClass = 'bg-green-600';
                        } else if (totalMinutes <= 10) {
                            performanceClass = 'bg-yellow-600';
                        } else {
                            performanceClass = 'bg-red-600';
                        }
                    }

                    driverRows += `
                        <tr class="border-b border-gray-600 hover:bg-gray-700">
                            <td class="px-3 py-2 font-medium text-white border-r border-gray-600">${driver.driver_name || ''}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${formattedRosteredDate}</td>
                            <td class="px-3 py-2 text-center border-r border-gray-600">
                                <span class="badge-shift ${shiftClass} text-xs px-2 py-1 rounded">${driver.shift || ''}</span>
                            </td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${driver.destination || '-'}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${formattedTime}</td>
                            <td class="px-3 py-2 text-center text-gray-300 border-r border-gray-600">${displayVehicle}</td>
                            <td class="px-3 py-2 text-center border-r border-gray-600">
                                <span class="${performanceClass} text-white px-2 py-1 rounded text-xs font-medium">${displayMatch || '-'}</span>
                            </td>
                            <td class="px-3 py-2 text-center border-r border-gray-600">
                                ${(() => {
                                    const tests = driver.breatho_tests || [];
                                    const tooltip = driver.breatho_result || 'No result';
                                    const mtdataPin = driver.mtdata_pin || '';
                                    
                                    if (tests.length === 0) {
                                        let greyTooltip = 'No result';
                                        if (mtdataPin) {
                                            greyTooltip += ' (looking for ID: ' + mtdataPin + ')';
                                        } else {
                                            greyTooltip += ' (MTData PIN missing)';
                                        }
                                        const escapedTooltip = greyTooltip.replace(/'/g, "\\'");
                                        return `<div class="flex items-center justify-center gap-1" title="${greyTooltip}">
                                            <svg class="breatho-circle-clickable" width="25" height="25" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" onclick="showBreathoPopup(event, '${escapedTooltip}')">
                                                <circle cx="10" cy="10" r="8" fill="#94A3B8" stroke="#1e293b" stroke-width="2"/>
                                            </svg>
                                        </div>`;
                                    }
                                    
                                    const escapedTooltip = tooltip.replace(/'/g, "\\'");
                                    let circles = '<div class="flex items-center justify-center gap-1" title="' + tooltip + '">';
                                    tests.forEach(test => {
                                        let color = '#94A3B8';
                                        if (test.status === 'green') color = '#2BCD72';
                                        else if (test.status === 'red') color = '#FF5370';
                                        
                                        circles += `<svg class="breatho-circle-clickable" width="25" height="25" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" onclick="showBreathoPopup(event, '${escapedTooltip}')">
                                            <circle cx="10" cy="10" r="8" fill="${color}" stroke="#1e293b" stroke-width="2"/>
                                        </svg>`;
                                    });
                                    circles += '</div>';
                                    return circles;
                                })()}
                            </td>
                            <td class="px-3 py-2 text-center">
                                <input type="text" 
                                       class="comment-input bg-transparent border border-gray-600 rounded px-2 py-1 text-xs text-white w-full max-w-xs focus:border-accent-500 focus:bg-gray-800 focus:outline-none" 
                                       data-driver="${driver.driver_name || ''}"
                                       data-date="${driver.rostered_date || ''}"
                                       value="${driver.mtdata_matching_comments || ''}"
                                       placeholder="Add comment..."
                                       maxlength="500">
                            </td>
                        </tr>
                    `;
                });
            }

            // Build expandable content
            const expandableContent = `
                <div class="bg-slate-800 bg-opacity-50 rounded-lg p-4">
                    <h4 class="text-sm font-semibold mb-3 text-accent-400">MTData Matching Details for ${formattedDate}</h4>
                    ${dayData.all_drivers && dayData.all_drivers.length > 0 ? `
                        <!-- OTDR Summary Tables -->
                        <div class="flex gap-4 flex-wrap">
                            ${allShiftsTable}
                            ${dsShiftTable}
                            ${nsShiftTable}
                        </div>
                        
                        <!-- Individual Driver Results Table -->
                        <div class="mt-6">
                            <h5 class="text-sm font-semibold mb-3 text-accent-400">Individual Driver Results</h5>
                            <div class="overflow-x-auto">
                                <table class="w-full min-w-max text-sm">
                                    <thead>
                                        <tr class="bg-gray-700 text-xs font-medium text-gray-300 uppercase tracking-wider">
                                            <th class="px-3 py-2 text-left border-r border-gray-600">Driver Name</th>
                                            <th class="px-3 py-2 text-center border-r border-gray-600">Rostered Date</th>
                                            <th class="px-3 py-2 text-center border-r border-gray-600">Shift</th>
                                            <th class="px-3 py-2 text-center border-r border-gray-600">Destination</th>
                                            <th class="px-3 py-2 text-center border-r border-gray-600">Time</th>
                                            <th class="px-3 py-2 text-center border-r border-gray-600">Prime Mover</th>
                                            <th class="px-3 py-2 text-center border-r border-gray-600">Difference Best Match</th>
                                            <th class="px-3 py-2 text-center border-r border-gray-600">Breatho</th>
                                            <th class="px-3 py-2 text-center">Comments</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        ${driverRows}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    ` : `
                        <p class="text-sm text-secondary">No MTData matching data available for this date.</p>
                    `}
                </div>
            `;

            return `
                <tr class="table-row ${rowClass} ${matchClass}" onclick="toggleDrivers('${dateId}')" style="cursor: pointer;">
                    <td class="px-4 py-4 whitespace-nowrap">
                        <div class="flex items-center">
                            <svg class="w-4 h-4 mr-2 expand-icon text-secondary" id="icon-${dateId}" fill="none" stroke="currentColor" viewBox="0 0 24 24" style="transform: ${isToday ? 'rotate(90deg)' : 'rotate(0deg)'};">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/>
                            </svg>
                            <div class="text-sm font-medium">${formattedDate}</div>
                            <div class="ml-2 text-xs text-secondary">${dayOfWeek}</div>
                            ${todayBadge}
                        </div>
                    </td>
                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center font-medium">
                        <span class="${otdrBadgeClass} text-white px-2 py-1 rounded text-xs font-medium">${otdrPercentage}%</span>
                    </td>
                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center">
                        <span class="bg-green-600 text-white px-2 py-1 rounded text-xs font-medium">${range_0_5min_percentage}%</span>
                    </td>
                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center">
                        <span class="bg-yellow-600 text-white px-2 py-1 rounded text-xs font-medium">${range_5_10min_percentage}%</span>
                    </td>
                    <td class="px-4 py-4 whitespace-nowrap text-sm text-center">
                        <span class="bg-red-600 text-white px-2 py-1 rounded text-xs font-medium">${range_10plus_percentage}%</span>
                    </td>
                </tr>
                <tr id="drivers-${dateId}" class="expandable-row">
                    <td colspan="8" class="px-4 py-4">
                        ${expandableContent}
                    </td>
                </tr>`;
        }

        // Helper function to render mobile performance card
        function renderMobilePerformanceCard(item, today) {
            const date = item.date;
            const dayData = item.day_data;

            const isToday = date === today;
            const isPast = date < today;
            const isFuture = date > today;

            const cardClass = isToday ? 'today-card' : (isPast ? 'opacity-60' : '');

            // Format date
            const formattedDate = new Date(date).toLocaleDateString('en-GB', {
                day: '2-digit',
                month: 'short',
                year: 'numeric'
            });
            const dayOfWeek = new Date(date).toLocaleDateString('en-GB', {
                weekday: 'long'
            });

            // Calculate OTDR metrics (same as desktop and PHP)
            let validMatches = 0;
            let range_0_5min = 0;
            let range_5_10min = 0;
            let range_10plus = 0;
            let bestMatches = [];

            if (dayData.all_drivers && dayData.all_drivers.length > 0) {
                dayData.all_drivers.forEach(driver => {
                    const bestMatch = driver.difference_best_match;
                    if (bestMatch && bestMatch !== '-' && bestMatch !== '' && bestMatch !== 'could not match') {
                        validMatches++;
                        bestMatches.push(bestMatch);

                        // Parse time difference
                        const timeParts = bestMatch.split(':');
                        let totalMinutes = 0;

                        if (timeParts.length === 3) {
                            totalMinutes = (parseInt(timeParts[0]) * 60) + parseInt(timeParts[1]) + (parseInt(timeParts[2]) / 60);
                        } else if (timeParts.length === 2) {
                            totalMinutes = parseInt(timeParts[0]) + (parseInt(timeParts[1]) / 60);
                        }

                        // Categorize performance
                        if (totalMinutes <= 5) {
                            range_0_5min++;
                        } else if (totalMinutes <= 10) {
                            range_5_10min++;
                        } else {
                            range_10plus++;
                        }
                    }
                });
            }

            // Calculate percentages
            const otdrPercentage = validMatches > 0 ? Math.round(((range_0_5min + range_5_10min) / validMatches) * 100) : 0;
            const range_0_5min_percentage = validMatches > 0 ? Math.round((range_0_5min / validMatches) * 100) : 0;
            const range_5_10min_percentage = validMatches > 0 ? Math.round((range_5_10min / validMatches) * 100) : 0;
            const range_10plus_percentage = validMatches > 0 ? Math.round((range_10plus / validMatches) * 100) : 0;

            // Calculate average best match
            function calculateAverageTimeDiff(timeDiffs) {
                let totalMinutes = 0;
                let count = 0;

                timeDiffs.forEach(timeDiff => {
                    const parts = timeDiff.split(':');
                    if (parts.length >= 2) {
                        const minutes = (parseInt(parts[0]) * 60) + parseInt(parts[1]);
                        if (!isNaN(minutes)) {
                            totalMinutes += minutes;
                            count++;
                        }
                    }
                });

                if (count === 0) return '-';

                const avgMinutes = Math.round(totalMinutes / count);
                const hours = Math.floor(avgMinutes / 60);
                const mins = avgMinutes % 60;

                return String(hours).padStart(2, '0') + ':' + String(mins).padStart(2, '0');
            }


            const avgBestMatch = bestMatches.length > 0 ? calculateAverageTimeDiff(bestMatches) : '-';

            // Determine OTDR badge color (same as desktop)
            let otdrBadgeClass = 'bg-gray-600'; // default
            if (validMatches > 0) {
                if (otdrPercentage >= 90) {
                    otdrBadgeClass = 'bg-green-600'; // Green for >= 90%
                } else if (otdrPercentage >= 80) {
                    otdrBadgeClass = 'bg-yellow-600'; // Yellow for 80-89%
                } else {
                    otdrBadgeClass = 'bg-red-600'; // Red for < 80%
                }
            }

            const dateIdMobile = date.replace(/-/g, '_') + '_mobile';
            const todayBadge = isToday ? '<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-accent-500 text-gray-900">Today</span>' : '';

            // Build expandable content for mobile (same as PHP)
            let expandableContent = '';
            if (dayData.all_drivers && dayData.all_drivers.length > 0) {
                expandableContent = '<h5 class="text-sm font-semibold mb-2 text-accent-400">MTData Matching Details</h5><div class="space-y-2">';

                dayData.all_drivers.forEach((driver, index) => {
                    const shift = (driver.shift || '').toUpperCase().trim();
                    let shiftClass = 'badge-default';

                    const shiftMapping = {
                        'RNR': 'badge-rnr',
                        'DS': 'badge-ds',
                        'NS': 'badge-ns',
                        'AL': 'badge-al',
                        'SL': 'badge-sl',
                        'PL': 'badge-pl',
                        'SD': 'badge-sd',
                        'INDUCTION': 'badge-induction',
                        'AVAILABLE': 'badge-available',
                        'SUPER': 'badge-super',
                        'LWOP': 'badge-lwop',
                        'OFFICE': 'badge-office'
                    };

                    if (shiftMapping[shift]) {
                        shiftClass = shiftMapping[shift];
                    }

                    const formattedTime = driver.time ? new Date('2000-01-01T' + driver.time).toLocaleTimeString('en-GB', {
                        hour: '2-digit',
                        minute: '2-digit',
                        hour12: false
                    }) : 'N/A';

                    // Handle future time logic for mobile
                    let mobileBestMatch = driver.difference_best_match || '-';
                    let mobileDisplayVehicle = driver.VehicleName || '-';

                    if (isToday && driver.time && mobileBestMatch === 'could not match') {
                        const currentTime = new Date().toTimeString().split(' ')[0];
                        const rosterTime = driver.time;

                        if (rosterTime > currentTime) {
                            mobileBestMatch = '-';
                        }
                    }

                    if (isToday && driver.time && mobileDisplayVehicle !== '-') {
                        const currentTime = new Date().toTimeString().split(' ')[0];
                        const rosterTime = driver.time;

                        if (rosterTime > currentTime) {
                            mobileDisplayVehicle = '-';
                        }
                    }

                    // Format time difference to HH:MM (remove seconds) and add +/- prefix
                    if (mobileBestMatch && mobileBestMatch !== '-' && mobileBestMatch !== '' && mobileBestMatch !== 'could not match') {
                        const timeParts = mobileBestMatch.split(':');
                        if (timeParts.length >= 2) {
                            const formattedTimeDiff = timeParts[0] + ':' + timeParts[1];

                            // Add +/- prefix based on best_match_timing
                            const bestMatchTiming = driver.best_match_timing || '';
                            if (bestMatchTiming === 'late') {
                                mobileBestMatch = '+' + formattedTimeDiff;
                            } else if (bestMatchTiming === 'early') {
                                mobileBestMatch = '-' + formattedTimeDiff;
                            } else {
                                mobileBestMatch = formattedTimeDiff;
                            }
                        }
                    }

                    expandableContent += `
                        <div class="bg-slate-700 bg-opacity-50 rounded p-3">
                            <div class="flex items-center justify-between mb-2">
                                <div class="flex items-center space-x-3">
                                    <span class="text-secondary text-xs w-6">${index + 1}.</span>
                                    <span class="font-medium text-sm">${driver.driver_name || ''}</span>
                                </div>
                                <div class="flex items-center space-x-2">
                                    <span class="badge-shift ${shiftClass} text-xs">${driver.shift || ''}</span>
                                    <span class="text-secondary text-xs">${formattedTime}</span>
                                </div>
                            </div>
                            <div class="grid grid-cols-2 gap-2 text-xs text-secondary">
                                <div><strong>Destination:</strong> ${driver.destination || '-'}</div>
                                <div><strong>Vehicle:</strong> ${mobileDisplayVehicle}</div>
                                <div><strong>Login Match:</strong> ${driver.nearest_match_login ? new Date('2000-01-01T' + driver.nearest_match_login).toLocaleTimeString('en-GB', {hour: '2-digit', minute: '2-digit', hour12: false}) : '-'}</div>
                                <div><strong>Login Diff:</strong> ${driver.difference_login || '-'}</div>
                                <div><strong>Yard Match:</strong> ${driver.nearest_match_leaving_yard ? new Date('2000-01-01T' + driver.nearest_match_leaving_yard).toLocaleTimeString('en-GB', {hour: '2-digit', minute: '2-digit', hour12: false}) : '-'}</div>
                                <div><strong>Yard Diff:</strong> ${driver.difference_leaving_yard || '-'}</div>
                                <div class="col-span-2"><strong>Best Match:</strong> ${mobileBestMatch}</div>
                                <div class="col-span-2">
                                    <strong>Breatho:</strong>
                                    ${(() => {
                                        const mobileTests = driver.breatho_tests || [];
                                        const mobileTooltip = driver.breatho_result || 'No result';
                                        const mobileMtdataPin = driver.mtdata_pin || '';
                                        
                                        if (mobileTests.length === 0) {
                                            let mobileGreyTooltip = 'No result';
                                            if (mobileMtdataPin) {
                                                mobileGreyTooltip += ' (looking for ID: ' + mobileMtdataPin + ')';
                                            } else {
                                                mobileGreyTooltip += ' (MTData PIN missing)';
                                            }
                                            const escapedMobileTooltip = mobileGreyTooltip.replace(/'/g, "\\'");
                                            return `<div class="flex items-center gap-1 mt-1" title="${mobileGreyTooltip}">
                                                <svg class="breatho-circle-clickable" width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" onclick="showBreathoPopup(event, '${escapedMobileTooltip}')">
                                                    <circle cx="10" cy="10" r="8" fill="#94A3B8" stroke="#1e293b" stroke-width="2"/>
                                                </svg>
                                            </div>`;
                                        }
                                        
                                        const escapedMobileTooltip = mobileTooltip.replace(/'/g, "\\'");
                                        let mobileCircles = '<div class="flex items-center gap-1 mt-1" title="' + mobileTooltip + '">';
                                        mobileTests.forEach(test => {
                                            let color = '#94A3B8';
                                            if (test.status === 'green') color = '#2BCD72';
                                            else if (test.status === 'red') color = '#FF5370';
                                            
                                            mobileCircles += `<svg class="breatho-circle-clickable" width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" onclick="showBreathoPopup(event, '${escapedMobileTooltip}')">
                                                <circle cx="10" cy="10" r="8" fill="${color}" stroke="#1e293b" stroke-width="2"/>
                                            </svg>`;
                                        });
                                        mobileCircles += '</div>';
                                        return mobileCircles;
                                    })()}
                                </div>
                                <div class="col-span-2">
                                    <strong>Comments:</strong>
                                    <input type="text" 
                                           class="comment-input bg-transparent border border-gray-600 rounded px-2 py-1 text-xs text-white w-full mt-1 focus:border-accent-500 focus:bg-gray-800 focus:outline-none" 
                                           data-driver="${driver.driver_name || ''}"
                                           data-date="${driver.rostered_date || ''}"
                                           value="${driver.mtdata_matching_comments || ''}"
                                           placeholder="Add comment..."
                                           maxlength="500">
                                </div>
                            </div>
                        </div>`;
                });

                expandableContent += '</div>';
            } else {
                expandableContent = '<h5 class="text-sm font-semibold mb-2 text-accent-400">MTData Matching Details</h5><p class="text-sm text-secondary">No MTData matching data available for this date.</p>';
            }

            return `
                <div class="mobile-card ${cardClass}" onclick="toggleMobileDrivers('${dateIdMobile}')">
                    <!-- Card Header -->
                    <div class="flex items-center justify-between mb-3">
                        <div class="flex items-center">
                            <svg class="w-4 h-4 mr-2 expand-icon text-secondary" id="icon-${dateIdMobile}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/>
                            </svg>
                            <div>
                                <h4 class="text-lg font-semibold">${formattedDate} <span class="text-sm text-secondary font-normal">${dayOfWeek}</span></h4>
                            </div>
                        </div>
                        <div class="text-right">
                            ${todayBadge}
                        </div>
                    </div>
                    
                    <!-- Separator -->
                    <div class="border-t border-gray-600 border-opacity-30 mb-4"></div>
                    
                    <!-- Card Content Grid -->
                    <div class="space-y-4">
                        <!-- OTDR Metrics Section (same as desktop) -->
                        <div>
                            <div class="grid grid-cols-2 gap-4 text-sm">
                                <div>
                                    <span class="text-secondary">Drivers:</span>
                                    <span class="ml-2 font-medium">${dayData.all_drivers ? dayData.all_drivers.length : 0}</span>
                                </div>
                                <div>
                                    <span class="text-secondary">OTDR:</span>
                                    <span class="ml-2">
                                        <span class="${otdrBadgeClass} text-white px-2 py-1 rounded text-xs font-medium">${otdrPercentage}%</span>
                                    </span>
                                </div>
                                <div>
                                    <span class="text-secondary">0-5m:</span>
                                    <span class="ml-2">
                                        <span class="bg-green-600 text-white px-2 py-1 rounded text-xs font-medium">${range_0_5min_percentage}%</span>
                                    </span>
                                </div>
                                <div>
                                    <span class="text-secondary">5-10m:</span>
                                    <span class="ml-2">
                                        <span class="bg-yellow-600 text-white px-2 py-1 rounded text-xs font-medium">${range_5_10min_percentage}%</span>
                                    </span>
                                </div>
                                <div>
                                    <span class="text-secondary">10m+:</span>
                                    <span class="ml-2">
                                        <span class="bg-red-600 text-white px-2 py-1 rounded text-xs font-medium">${range_10plus_percentage}%</span>
                                    </span>
                                </div>
                                <div>
                                    <span class="text-secondary">Avg Best Match:</span>
                                    <span class="ml-2 font-medium">${avgBestMatch}</span>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Expandable drivers section for mobile -->
                    <div id="mobile-drivers-${dateIdMobile}" class="mobile-expandable">
                        ${expandableContent}
                    </div>
                </div>`;
        }
    </script>
</body>

</html>