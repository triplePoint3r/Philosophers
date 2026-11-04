/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   init_philo.c                                       :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: zshkukan <zshkukan@student.42amman.com>    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/06/15 08:55:41 by zshkukan          #+#    #+#             */
/*   Updated: 2026/06/16 18:34:32 by zshkukan         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "header.h"

void	clean_table(t_table *t)
{
	int	i;

	i = 0;
	if (t->forks)
	{
		while (i < t->n_philosophers)
		{
			pthread_mutex_destroy(&t->forks[i]);
			pthread_mutex_destroy(&t->philo[i].meal_lock);
			i++;
		}
		free(t->forks);
	}
	pthread_mutex_destroy(&t->print_lock);
	pthread_mutex_destroy(&t->end_lock);
	free(t->philo);
	free(t);
}

static int	init_philos(t_table *t)
{
	int	i;

	t->philo = malloc(t->n_philosophers * sizeof(t_philo));
	if (!t->philo)
		return (1);
	i = 0;
	while (i < t->n_philosophers)
	{
		t->philo[i].id = i + 1;
		t->philo[i].table = t;
		t->philo[i].last_time_eat = 0;
		t->philo[i].meals = 0;
		t->philo[i].left_fork = &t->forks[i];
		t->philo[i].right_fork = &t->forks[(i + 1) % t->n_philosophers];
		if (pthread_mutex_init(&t->philo[i].meal_lock, NULL) != 0)
			return (1);
		i++;
	}
	return (0);
}

static int	init_forks(t_table *t)
{
	int	i;

	t->forks = malloc(t->n_philosophers * sizeof(pthread_mutex_t));
	if (!t->forks)
		return (1);
	i = 0;
	while (i < t->n_philosophers)
	{
		if (pthread_mutex_init(&t->forks[i], NULL) != 0)
			return (1);
		i++;
	}
	return (0);
}

static int	init_table(int argc, char **args, t_table *table)
{
	table->n_philosophers = atol_p(args[1]);
	table->time_to_die = atol_p(args[2]);
	table->time_to_eat = atol_p(args[3]);
	table->time_to_sleep = atol_p(args[4]);
	table->simulation_end = 0;
	if (pthread_mutex_init(&table->print_lock, NULL) != 0)
		return (1);
	if (pthread_mutex_init(&table->end_lock, NULL) != 0)
	{
		pthread_mutex_destroy(&table->print_lock);
		return (1);
	}
	if (table->n_philosophers < 1 || table->time_to_die <= 0
		|| table->time_to_eat <= 0 || table->time_to_sleep <= 0)
		return (1);
	if (argc == 6)
	{
		table->num_of_meals = atol_p(args[5]);
		if (table->num_of_meals < 1)
			return (1);
	}
	else
		table->num_of_meals = -1;
	return (0);
}

t_table	*init_program(int argc, char **args)
{
	t_table	*table;

	table = malloc(sizeof(t_table) * 1);
	if (!table)
		return (NULL);
	memset(table, 0, sizeof(t_table));
	if (init_table(argc, args, table))
	{
		clean_table(table);
		return (NULL);
	}
	if (init_forks(table))
	{
		clean_table(table);
		return (NULL);
	}
	if (init_philos(table))
	{
		clean_table(table);
		return (NULL);
	}
	return (table);
}
