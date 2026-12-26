-- Desenvolvimento local. A aplicação usa um papel que não é dono das tabelas,
-- para que o Row Level Security valha para ela (decisão 0004).
create role bellorah_app login password 'bellorah_app_dev';
create database bellorah_test owner bellorah_owner;
