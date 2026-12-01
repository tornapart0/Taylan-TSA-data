// Earth Engine Code Editor. Replace the example gauge and dates before running.
// The station ID must match nodes.csv. Keep date batches small.
var stations = ee.FeatureCollection([
  ee.Feature(ee.Geometry.Point([-76.88, 40.26]), {node_id: 'replace_with_gauge_id'})
]);
var start = '2024-05-01';
var end = '2024-06-01';  // exclusive
var availabilityLagHours = 72;  // proxy; replace with actual delivery times for operational validation
var buffers = stations.map(function (station) { return station.buffer(500); });
var elevation = ee.Image('NASA/NASADEM_HGT/001').select('elevation').rename('elevation_m');
var scenes = ee.ImageCollection('COPERNICUS/S1_GRD')
  .filterBounds(buffers.geometry()).filterDate(start, end)
  .filter(ee.Filter.eq('instrumentMode', 'IW'))
  .filter(ee.Filter.eq('orbitProperties_pass', 'DESCENDING'))
  .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
  .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
  .select(['VV', 'VH'], ['vv_db', 'vh_db']);
var observations = ee.FeatureCollection(scenes.toList(scenes.size().max(1)).map(function (item) {
  var image = ee.Image(item);
  var acquired = ee.Date(image.get('system:time_start'));
  var available = acquired.advance(availabilityLagHours, 'hour');
  return image.addBands(elevation).reduceRegions({
    collection: buffers, reducer: ee.Reducer.median(), scale: 30, tileScale: 4
  }).filter(ee.Filter.notNull(['vv_db', 'vh_db', 'elevation_m'])).map(function (feature) {
    return ee.Feature(null, feature.toDictionary(['node_id', 'vv_db', 'vh_db', 'elevation_m']))
      .set('acquired_utc', acquired.format("yyyy-MM-dd'T'HH:mm:ss'Z'", 'UTC'))
      .set('available_utc', available.format("yyyy-MM-dd'T'HH:mm:ss'Z'", 'UTC'));
  });
})).flatten();
Map.centerObject(stations);
Map.addLayer(elevation.clip(buffers.geometry()), {min: 0, max: 300}, 'Gauge surroundings: elevation');
Map.addLayer(buffers, {}, 'Gauge sampling buffers');
Export.table.toDrive({
  collection: observations, description: 'flood_satellite', fileNamePrefix: 'satellite',
  fileFormat: 'CSV', selectors: ['node_id', 'acquired_utc', 'available_utc', 'vv_db', 'vh_db', 'elevation_m']
});
