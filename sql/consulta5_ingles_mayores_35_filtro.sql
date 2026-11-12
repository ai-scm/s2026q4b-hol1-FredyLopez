SELECT
    user_id,
    name,
    city,
    age,
    languages
FROM "AwsDataCatalog"."bld-tseed-workshop-fredylopez"."fredy_lopez"
WHERE TRY_CAST(age AS INTEGER) > 35
  AND languages LIKE '%English%';